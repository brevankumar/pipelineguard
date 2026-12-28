
import math
from typing import Any


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:
    """
    Calculate cosine similarity between two vectors.
    """

    if not vector_a or not vector_b:
        raise ValueError("Vectors cannot be empty.")

    if len(vector_a) != len(vector_b):
        raise ValueError(
            "Both vectors must have the same dimensions."
        )

    for vector in (vector_a, vector_b):
        if any(
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            for value in vector
        ):
            raise ValueError(
                "Vectors must contain finite numeric values."
            )

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def _matches_filters(
    chunk: dict[str, Any],
    filters: dict[str, Any] | None,
) -> bool:
    """
    Apply exact-match filters to chunk fields or metadata.
    """

    if not filters:
        return True

    metadata = chunk.get("metadata", {})

    for field, expected_value in filters.items():
        actual_value = chunk.get(
            field,
            metadata.get(field),
        )

        if actual_value != expected_value:
            return False

    return True


def local_search(
    chunks: list[dict[str, Any]],
    query_embedding: list[float],
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Search embedded document chunks using cosine similarity.

    Args:
        chunks: Embedded knowledge chunks.
        query_embedding: Embedding of the user's question.
        top_k: Maximum number of results to return.
        filters: Optional exact-match metadata filters.

    Returns:
        Chunks sorted by similarity score, highest first.
    """

    # Validate input collection.
    if not isinstance(chunks, list):
        raise ValueError("chunks must be a list.")

    if not isinstance(query_embedding, (list, tuple)):
        raise ValueError(
            "query_embedding must be a list or tuple."
        )

    if not query_embedding:
        raise ValueError(
            "query_embedding cannot be empty."
        )

    if any(
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        for value in query_embedding
    ):
        raise ValueError(
            "query_embedding must contain finite numeric values."
        )

    # Validate result limit.
    if not isinstance(top_k, int) or isinstance(top_k, bool):
        raise ValueError("top_k must be an integer.")

    if top_k <= 0:
        raise ValueError(
            "top_k must be greater than zero."
        )

    # Validate optional metadata filters.
    if filters is not None and not isinstance(filters, dict):
        raise ValueError("filters must be a dictionary.")

    results = []

    for index, chunk in enumerate(chunks):

        if not isinstance(chunk, dict):
            raise ValueError(
                f"Chunk at index {index} must be a dictionary."
            )

        if not _matches_filters(chunk, filters):
            continue

        embedding = chunk.get("embedding")

        if not isinstance(embedding, (list, tuple)) or not embedding:
            raise ValueError(
                f"Chunk at index {index} has an invalid embedding."
            )

        score = cosine_similarity(
            list(query_embedding),
            list(embedding),
        )

        result = {
            **chunk,
            "similarity_score": score,
        }

        results.append(result)

    results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True,
    )

    return results[:top_k]
