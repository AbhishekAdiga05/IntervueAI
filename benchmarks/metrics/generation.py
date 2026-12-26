"""Question generation quality rubric, faithfulness, and duplication metrics."""

from __future__ import annotations

import re
from typing import Any, Sequence

from benchmarks.metrics.retrieval import cosine_similarity

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "can", "may", "might", "how", "what", "when", "where", "why", "which", "who",
    "you", "your", "they", "their", "this", "that", "these", "those", "it", "its",
    "as", "if", "into", "about", "using", "used", "use", "tell", "me", "walk",
    "describe", "explain", "design", "experience", "system", "systems",
}

_SENIOR_DEPTH_TERMS = {
    "trade-off", "tradeoff", "trade-offs", "tradeoffs", "scale", "scalability",
    "bottleneck", "latency", "throughput", "failure", "failover", "idempotent",
    "architecture", "consistency", "partition", "concurrency", "deadlock",
    "distributed", "monitoring", "profiling", "mitigate", "optimize", "isolation",
    "security", "governance", "drift", "backpressure", "circuit", "retry",
}

_JUNIOR_EASY_TERMS = {
    "what is", "difference between", "define", "basic", "simple", "example",
    "purpose of", "how do you", "when would you use",
}


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9][a-z0-9_+.-]*", text.lower()))
    return {t for t in tokens if len(t) > 2 and t not in _STOPWORDS}


def score_faithfulness(
    question: str,
    retrieved_contexts: Sequence[str],
    question_embedding: Sequence[float] | None = None,
    context_embeddings: Sequence[Sequence[float]] | None = None,
) -> float:
    """Measure how grounded a generated question is in the retrieved RAG context [0, 1].

    Combines lexical grounding (fraction of technical terms in the question that
    appear in the retrieved context) with semantic grounding (max cosine similarity
    between the question and retrieved chunks).
    """
    if not question.strip() or not retrieved_contexts:
        return 0.0

    context_blob = " ".join(retrieved_contexts)
    q_tokens = _tokenize(question)
    c_tokens = _tokenize(context_blob)

    if not q_tokens:
        lexical_grounding = 0.0
    else:
        overlap = len(q_tokens & c_tokens)
        # Technical questions naturally include conversational framing words;
        # normalize by min(len(q_tokens), 12) so concise grounded questions aren't penalized.
        denom = max(1, min(len(q_tokens), 12))
        lexical_grounding = min(1.0, overlap / float(denom))

    if question_embedding and context_embeddings:
        sims = [
            max(0.0, cosine_similarity(question_embedding, emb))
            for emb in context_embeddings
        ]
        semantic_grounding = max(sims) if sims else 0.0
        score = 0.4 * lexical_grounding + 0.6 * semantic_grounding
    else:
        score = lexical_grounding

    return round(min(1.0, max(0.0, score)), 4)


def _relevance_score_0_to_5(
    question: str,
    reference_text: str,
    question_embedding: Sequence[float] | None,
    reference_embedding: Sequence[float] | None,
) -> float:
    q_tokens = _tokenize(question)
    r_tokens = _tokenize(reference_text)
    overlap_ratio = len(q_tokens & r_tokens) / float(max(1, min(len(q_tokens), 10)))
    overlap_ratio = min(1.0, overlap_ratio)

    if question_embedding and reference_embedding:
        sim = max(0.0, cosine_similarity(question_embedding, reference_embedding))
        # MiniLM cosine similarity for related QA pairs typically sits in [0.25, 0.75]
        scaled_sim = min(1.0, sim / 0.65)
        combined = 0.65 * scaled_sim + 0.35 * overlap_ratio
    else:
        combined = overlap_ratio
    return round(min(5.0, max(0.0, combined * 5.0)), 2)


def _technical_accuracy_0_to_5(question: str, expected_keywords: Sequence[str]) -> float:
    q_lower = question.lower().strip()
    if not q_lower or len(q_lower) < 20:
        return 0.0

    score = 0.0
    # 1. Valid interview question structure (up to 1.5 pts)
    if "?" in q_lower:
        score += 1.5
    elif any(q_lower.startswith(prefix) for prefix in ("explain", "describe", "walk me", "how", "design")):
        score += 1.0

    # 2. Domain keyword alignment (up to 2.5 pts)
    keywords = [kw.lower() for kw in expected_keywords if kw.strip()]
    if keywords:
        hits = sum(1 for kw in keywords if kw in q_lower)
        score += 2.5 * min(1.0, hits / float(max(1, min(len(keywords), 3))))
    else:
        score += 1.5

    # 3. Non-boilerplate / coherent length (up to 1.0 pt)
    word_count = len(q_lower.split())
    if 10 <= word_count <= 90:
        score += 1.0
    elif word_count > 5:
        score += 0.5

    return round(min(5.0, score), 2)


def _difficulty_appropriateness_0_to_5(
    question: str,
    level: str,
    difficulty: str,
) -> float:
    q_lower = question.lower()
    depth_hits = sum(1 for term in _SENIOR_DEPTH_TERMS if term in q_lower)
    easy_hits = sum(1 for term in _JUNIOR_EASY_TERMS if term in q_lower)
    word_count = len(q_lower.split())

    expects_high_depth = level in {"senior", "staff"} or difficulty == "hard"
    expects_easy = difficulty == "easy" or level == "junior"

    if expects_high_depth:
        base = 2.5
        base += min(2.0, depth_hits * 0.75)
        if word_count >= 14:
            base += 0.5
        return round(min(5.0, base), 2)
    if expects_easy:
        base = 3.5
        if easy_hits > 0 or word_count <= 35:
            base += 1.5
        return round(min(5.0, base), 2)

    # Medium / mid-level
    base = 3.5 + min(1.0, depth_hits * 0.5)
    if 10 <= word_count <= 60:
        base += 0.5
    return round(min(5.0, base), 2)


def score_question_quality(
    question: str,
    resume_text: str,
    job_description: str,
    expected_keywords: Sequence[str],
    level: str,
    difficulty: str,
    retrieved_contexts: Sequence[str],
    question_embedding: Sequence[float] | None = None,
    resume_embedding: Sequence[float] | None = None,
    jd_embedding: Sequence[float] | None = None,
    context_embeddings: Sequence[Sequence[float]] | None = None,
) -> dict[str, float]:
    """Score a generated interview question across all rubric dimensions (0-5 scale)."""
    resume_rel = _relevance_score_0_to_5(question, resume_text, question_embedding, resume_embedding)
    jd_rel = _relevance_score_0_to_5(question, job_description, question_embedding, jd_embedding)
    tech_acc = _technical_accuracy_0_to_5(question, expected_keywords)
    diff_app = _difficulty_appropriateness_0_to_5(question, level, difficulty)
    faithfulness = score_faithfulness(
        question=question,
        retrieved_contexts=retrieved_contexts,
        question_embedding=question_embedding,
        context_embeddings=context_embeddings,
    )

    overall_quality = round((resume_rel + jd_rel + tech_acc + diff_app) / 4.0, 2)
    return {
        "resume_relevance_score": resume_rel,
        "jd_relevance_score": jd_rel,
        "technical_accuracy_score": tech_acc,
        "difficulty_appropriateness_score": diff_app,
        "overall_quality_score": overall_quality,
        "faithfulness_score": faithfulness,
    }


def compute_duplication_metrics(
    questions: Sequence[str],
    question_embeddings: Sequence[Sequence[float]] | None = None,
    similarity_threshold: float = 0.80,
) -> dict[str, Any]:
    """Compute pairwise duplication rate across generated questions."""
    valid = [(i, q.strip()) for i, q in enumerate(questions) if q and q.strip()]
    n = len(valid)
    if n < 2:
        return {
            "total_questions": n,
            "duplicate_pairs": 0,
            "duplication_rate": 0.0,
            "non_duplication_score": 5.0 if n == 1 else 0.0,
            "max_pairwise_similarity": 0.0,
        }

    duplicate_pairs = 0
    total_pairs = 0
    max_sim = 0.0

    for idx_a in range(n):
        orig_i, q_a = valid[idx_a]
        tok_a = _tokenize(q_a)
        for idx_b in range(idx_a + 1, n):
            orig_j, q_b = valid[idx_b]
            tok_b = _tokenize(q_b)
            union = tok_a | tok_b
            jaccard = len(tok_a & tok_b) / float(len(union)) if union else 0.0

            if question_embeddings and orig_i < len(question_embeddings) and orig_j < len(question_embeddings):
                cos_sim = max(0.0, cosine_similarity(question_embeddings[orig_i], question_embeddings[orig_j]))
                sim = max(jaccard, cos_sim)
            else:
                sim = jaccard

            total_pairs += 1
            if sim > max_sim:
                max_sim = sim
            if sim >= similarity_threshold or q_a.lower() == q_b.lower():
                duplicate_pairs += 1

    dup_rate = duplicate_pairs / float(total_pairs) if total_pairs else 0.0
    non_dup_score = round(max(0.0, (1.0 - dup_rate) * 5.0), 2)
    return {
        "total_questions": n,
        "duplicate_pairs": duplicate_pairs,
        "duplication_rate": round(dup_rate, 4),
        "non_duplication_score": non_dup_score,
        "max_pairwise_similarity": round(max_sim, 4),
    }
