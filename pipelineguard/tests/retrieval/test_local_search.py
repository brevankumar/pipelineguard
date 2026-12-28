
import pytest

from pipelineguard.retrieval.local_search import (
    cosine_similarity,
    local_search,
)


def sample_chunks():
    return [
        {
            "chunk_id": "chunk_1",
            "document_type": "runbook",
            "content": "Unity Catalog storage credentials.",
            "embedding": [1.0, 0.0, 0.0],
        },
        {
            "chunk_id": "chunk_2",
            "document_type": "runbook",
            "content": "External location permissions.",
            "embedding": [0.9, 0.1, 0.0],
        },
        {
            "chunk_id": "chunk_3",
            "document_type": "documentation",
            "content": "Delta Lake optimization.",
            "embedding": [0.0, 1.0, 0.0],
        },
    ]


def test_cosine_similarity():
    score = cosine_similarity(
        [1.0, 0.0],
        [1.0, 0.0],
    )

    assert score == pytest.approx(1.0)


def test_orthogonal_vectors():
    score = cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0],
    )

    assert score == pytest.approx(0.0)


def test_opposite_vectors():
    score = cosine_similarity(
        [1.0, 0.0],
        [-1.0, 0.0],
    )

    assert score == pytest.approx(-1.0)


def test_dimension_mismatch():
    with pytest.raises(ValueError):
        cosine_similarity(
            [1.0, 0.0],
            [1.0, 0.0, 0.0],
        )


def test_local_search_ranking():
    results = local_search(
        chunks=sample_chunks(),
        query_embedding=[1.0, 0.0, 0.0],
        top_k=2,
    )

    assert len(results) == 2
    assert results[0]["chunk_id"] == "chunk_1"
    assert results[1]["chunk_id"] == "chunk_2"

    assert (
        results[0]["similarity_score"]
        >= results[1]["similarity_score"]
    )


def test_local_search_metadata_filter():
    results = local_search(
        chunks=sample_chunks(),
        query_embedding=[1.0, 0.0, 0.0],
        filters={
            "document_type": "runbook"
        },
    )

    assert len(results) == 2

    assert all(
        item["document_type"] == "runbook"
        for item in results
    )


def test_empty_chunks():
    results = local_search(
        chunks=[],
        query_embedding=[1.0, 0.0, 0.0],
    )

    assert results == []


def test_invalid_top_k():
    with pytest.raises(ValueError):
        local_search(
            chunks=sample_chunks(),
            query_embedding=[1.0, 0.0, 0.0],
            top_k=0,
        )


def test_invalid_query_embedding():
    with pytest.raises(ValueError):
        local_search(
            chunks=sample_chunks(),
            query_embedding=[],
        )


def test_zero_vector():
    score = cosine_similarity(
        [0.0, 0.0],
        [1.0, 0.0],
    )

    assert score == 0.0
