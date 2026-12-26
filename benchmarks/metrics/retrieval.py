"""Deterministic RAG retrieval metrics against manually labelled ground-truth chunks."""

from __future__ import annotations

import math
from typing import Any, Sequence


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def is_chunk_relevant(chunk_text: str, expected_markers: Sequence[str]) -> bool:
    """Return True if a retrieved chunk contains any manually labelled ground-truth marker."""
    normalized = chunk_text.lower()
    return any(marker.lower() in normalized for marker in expected_markers if marker.strip())


def precision_at_k(relevance_flags: Sequence[bool], k: int) -> float:
    """Fraction of top-k retrieved chunks that are relevant."""
    if k <= 0:
        return 0.0
    top_k = list(relevance_flags[:k])
    if not top_k:
        return 0.0
    return sum(1 for flag in top_k if flag) / float(k)


def recall_at_k(
    retrieved_texts: Sequence[str],
    expected_markers: Sequence[str],
    k: int,
) -> float:
    """Fraction of ground-truth relevant chunk markers found in the top-k retrieved chunks."""
    markers = [m.strip().lower() for m in expected_markers if m.strip()]
    if not markers:
        return 0.0
    top_k_texts = [t.lower() for t in retrieved_texts[:k]]
    matched = sum(
        1 for marker in markers if any(marker in chunk for chunk in top_k_texts)
    )
    return matched / float(len(markers))


def reciprocal_rank(relevance_flags: Sequence[bool]) -> float:
    """Reciprocal rank of the first relevant chunk (1/rank), or 0.0 if none."""
    for idx, is_rel in enumerate(relevance_flags, start=1):
        if is_rel:
            return 1.0 / float(idx)
    return 0.0


def compute_context_relevance(
    query_embedding: Sequence[float] | None,
    chunk_embeddings: Sequence[Sequence[float]] | None,
    relevance_flags: Sequence[bool],
    k: int,
) -> float:
    """Compute context relevance in [0, 1] from embedding similarity and label precision.

    Combines mean positive cosine similarity between query and top-k chunks (50%)
    with Precision@k against manually labelled chunks (50%), or falls back to
    Precision@k if embeddings are not provided.
    """
    p_at_k = precision_at_k(relevance_flags, k)
    if not query_embedding or not chunk_embeddings:
        return round(p_at_k, 4)

    sims = [
        max(0.0, cosine_similarity(query_embedding, emb))
        for emb in list(chunk_embeddings)[:k]
    ]
    mean_sim = sum(sims) / len(sims) if sims else 0.0
    score = 0.5 * mean_sim + 0.5 * p_at_k
    return round(min(1.0, max(0.0, score)), 4)


def evaluate_retrieval_query(
    retrieved_docs: Sequence[Any],
    expected_markers: Sequence[str],
    expected_sources: Sequence[str],
    query_embedding: Sequence[float] | None = None,
    chunk_embeddings: Sequence[Sequence[float]] | None = None,
    k: int = 5,
    production_k: int = 3,
) -> dict[str, Any]:
    """Evaluate a single retrieval call at both evaluation K (5) and production K (3)."""
    texts = [getattr(doc, "page_content", "") for doc in retrieved_docs]
    sources = [str(getattr(doc, "metadata", {}).get("source", "")) for doc in retrieved_docs]
    flags = [is_chunk_relevant(text, expected_markers) for text in texts]

    source_match = any(src in expected_sources for src in sources[:k]) if expected_sources else True

    return {
        "retrieved_count": len(texts),
        "precision_at_k": round(precision_at_k(flags, k), 4),
        "recall_at_k": round(recall_at_k(texts, expected_markers, k), 4),
        "precision_at_prod_k": round(precision_at_k(flags, production_k), 4),
        "recall_at_prod_k": round(recall_at_k(texts, expected_markers, production_k), 4),
        "mrr": round(reciprocal_rank(flags[:k]), 4),
        "context_relevance": compute_context_relevance(
            query_embedding=query_embedding,
            chunk_embeddings=chunk_embeddings,
            relevance_flags=flags,
            k=k,
        ),
        "source_hit": source_match,
    }
