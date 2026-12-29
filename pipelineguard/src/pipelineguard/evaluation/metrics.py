
"""Evaluation metrics for PipelineGuard retrieval and RAG workflows.

Includes:
- Precision@K
- Recall@K
- Reciprocal Rank (RR)
- Mean Reciprocal Rank (MRR)
- Discounted Cumulative Gain (DCG@K)
- Normalized Discounted Cumulative Gain (NDCG@K)

Run the built-in self-tests:
    python -m pipelineguard.evaluation.metrics
"""

from collections.abc import Iterable, Mapping, Sequence
from math import log2, isfinite
from typing import Any


def _validate_k(k: int) -> None:
    """Validate the top-k value."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an integer.")

    if k <= 0:
        raise ValueError("k must be greater than zero.")


def _validate_ranked_results(
    ranked_results: Sequence[str],
) -> None:
    """Validate retrieved document IDs."""
    if isinstance(ranked_results, (str, bytes)):
        raise TypeError("ranked_results must be a sequence of document IDs.")

    if not isinstance(ranked_results, Sequence):
        raise TypeError("ranked_results must be a sequence.")

    if any(not isinstance(item, str) or not item.strip()
           for item in ranked_results):
        raise ValueError("Every retrieved document ID must be a non-empty string.")


def _validate_relevant_documents(
    relevant_documents: Iterable[str],
) -> set[str]:
    """Validate and normalize relevant document IDs."""
    if isinstance(relevant_documents, (str, bytes)):
        raise TypeError("relevant_documents must be an iterable of document IDs.")

    try:
        documents = list(relevant_documents)
    except TypeError as exc:
        raise TypeError(
            "relevant_documents must be an iterable."
        ) from exc

    if any(not isinstance(item, str) or not item.strip()
           for item in documents):
        raise ValueError("Every relevant document ID must be a non-empty string.")

    return set(documents)


def precision_at_k(
    ranked_results: Sequence[str],
    relevant_documents: Iterable[str],
    k: int = 5,
) -> float:
    """Calculate Precision@K.

    Precision@K = relevant retrieved documents in top K / K.

    Duplicate retrieved document IDs count only once.
    """
    _validate_k(k)
    _validate_ranked_results(ranked_results)

    relevant = _validate_relevant_documents(relevant_documents)
    retrieved = ranked_results[:k]

    relevant_count = len(set(retrieved) & relevant)

    return relevant_count / k


def recall_at_k(
    ranked_results: Sequence[str],
    relevant_documents: Iterable[str],
    k: int = 5,
) -> float:
    """Calculate Recall@K.

    Recall@K = relevant retrieved documents in top K
               / total relevant documents.

    Returns 0.0 when there are no relevant documents.
    """
    _validate_k(k)
    _validate_ranked_results(ranked_results)

    relevant = _validate_relevant_documents(relevant_documents)

    if not relevant:
        return 0.0

    retrieved = set(ranked_results[:k])
    relevant_retrieved = len(retrieved & relevant)

    return relevant_retrieved / len(relevant)


def reciprocal_rank(
    ranked_results: Sequence[str],
    relevant_documents: Iterable[str],
) -> float:
    """Calculate Reciprocal Rank for one query.

    RR = 1 / rank of the first relevant retrieved document.

    Returns 0.0 if no relevant document is retrieved.
    """
    _validate_ranked_results(ranked_results)
    relevant = _validate_relevant_documents(relevant_documents)

    for rank, document_id in enumerate(ranked_results, start=1):
        if document_id in relevant:
            return 1.0 / rank

    return 0.0


def mean_reciprocal_rank(
    query_results: Sequence[Sequence[str]],
    relevant_per_query: Sequence[Iterable[str]],
) -> float:
    """Calculate Mean Reciprocal Rank across multiple queries.

    MRR = sum of reciprocal ranks / number of queries.
    """
    if len(query_results) != len(relevant_per_query):
        raise ValueError(
            "query_results and relevant_per_query must have equal lengths."
        )

    if not query_results:
        return 0.0

    reciprocal_ranks = [
        reciprocal_rank(results, relevant)
        for results, relevant in zip(
            query_results,
            relevant_per_query,
        )
    ]

    return sum(reciprocal_ranks) / len(reciprocal_ranks)


def dcg_at_k(
    relevance_scores: Sequence[float],
    k: int = 5,
) -> float:
    """Calculate Discounted Cumulative Gain@K.

    DCG@K = sum((2^relevance - 1) / log2(rank + 1))

    Rank starts at 1.
    """
    _validate_k(k)

    if isinstance(relevance_scores, (str, bytes)):
        raise TypeError("relevance_scores must be a sequence of numbers.")

    if not isinstance(relevance_scores, Sequence):
        raise TypeError("relevance_scores must be a sequence.")

    total = 0.0

    for rank, score in enumerate(relevance_scores[:k], start=1):
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise TypeError("Relevance scores must be numeric.")

        if not isfinite(score) or score < 0:
            raise ValueError(
                "Relevance scores must be finite and non-negative."
            )

        total += (2 ** score - 1) / log2(rank + 1)

    return total


def ndcg_at_k(
    relevance_scores: Sequence[float],
    k: int = 5,
) -> float:
    """Calculate Normalized Discounted Cumulative Gain@K.

    Normalizes DCG using the ideal ordering of relevance scores.

    Returns 0.0 when ideal DCG is zero.
    """
    _validate_k(k)

    actual_dcg = dcg_at_k(relevance_scores, k)

    ideal_scores = sorted(
        relevance_scores,
        reverse=True,
    )

    ideal_dcg = dcg_at_k(ideal_scores, k)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def evaluate_retrieval(
    ranked_results: Sequence[str],
    relevant_documents: Iterable[str],
    k: int = 5,
) -> dict[str, float]:
    """Calculate the main retrieval metrics for one query."""
    relevant = _validate_relevant_documents(relevant_documents)

    return {
        f"precision@{k}": precision_at_k(
            ranked_results, relevant, k
        ),
        f"recall@{k}": recall_at_k(
            ranked_results, relevant, k
        ),
        "reciprocal_rank": reciprocal_rank(
            ranked_results, relevant
        ),
    }


# -------------------------------------------------------------------
# Built-in self-tests
# -------------------------------------------------------------------

def run_self_tests() -> None:
    """Run basic metric tests without external testing dependencies."""

    ranked = ["doc_1", "doc_2", "doc_3", "doc_4"]
    relevant = {"doc_1", "doc_3", "doc_5"}

    # Precision@K: 2 relevant documents / 3
    assert precision_at_k(ranked, relevant, 3) == 2 / 3

    # Recall@K: 2 relevant documents / 3 total relevant
    assert recall_at_k(ranked, relevant, 3) == 2 / 3

    # First relevant result is at rank 1
    assert reciprocal_rank(ranked, relevant) == 1.0

    # First relevant result is at rank 2
    assert reciprocal_rank(
        ["doc_x", "doc_3", "doc_y"],
        relevant,
    ) == 0.5

    # No relevant result
    assert reciprocal_rank(
        ["doc_x", "doc_y"],
        relevant,
    ) == 0.0

    # MRR: (1 + 0.5 + 0) / 3
    mrr = mean_reciprocal_rank(
        [
            ["doc_1", "doc_x"],
            ["doc_x", "doc_3"],
            ["doc_x", "doc_y"],
        ],
        [
            relevant,
            relevant,
            relevant,
        ],
    )
    assert abs(mrr - 0.5) < 1e-9

    # DCG
    dcg = dcg_at_k([3, 2, 1], 3)
    assert dcg > 0

    # Perfect ranking produces NDCG = 1
    assert ndcg_at_k([3, 2, 1], 3) == 1.0

    # Reversed ranking has lower NDCG
    assert ndcg_at_k([1, 2, 3], 3) < 1.0

    # Zero relevance produces zero NDCG
    assert ndcg_at_k([0, 0, 0], 3) == 0.0

    # Empty relevant documents
    assert recall_at_k(ranked, set(), 3) == 0.0

    # Combined evaluation
    results = evaluate_retrieval(ranked, relevant, 3)

    assert results["precision@3"] == 2 / 3
    assert results["recall@3"] == 2 / 3
    assert results["reciprocal_rank"] == 1.0

    # Validation tests
    try:
        precision_at_k(ranked, relevant, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid K should raise ValueError.")

    try:
        dcg_at_k([1, -1, 2], 3)
    except ValueError:
        pass
    else:
        raise AssertionError("Negative relevance should raise ValueError.")

    print("All metrics self-tests passed.")


if __name__ == "__main__":
    run_self_tests()
