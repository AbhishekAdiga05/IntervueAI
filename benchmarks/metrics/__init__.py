"""RAG retrieval and question generation evaluation metrics."""

from benchmarks.metrics.generation import (
    compute_duplication_metrics,
    score_faithfulness,
    score_question_quality,
)
from benchmarks.metrics.retrieval import (
    compute_context_relevance,
    cosine_similarity,
    evaluate_retrieval_query,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)

__all__ = [
    "compute_context_relevance",
    "compute_duplication_metrics",
    "cosine_similarity",
    "evaluate_retrieval_query",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
    "score_faithfulness",
    "score_question_quality",
]
