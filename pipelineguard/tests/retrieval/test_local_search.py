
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


def test_zero_vector():
    score = cosine_similarity(
        [0.0, 0.0],
        [1.0, 0.0],
    )

    assert score == 0.0


def test_cosine_similarity_empty_vector():
    with pytest.raises(ValueError):
        cosine_similarity([], [1.0])


@pytest.mark.parametrize(
    "vector",
    [
        [1.0, float("nan")],
        [1.0, float("inf")],
        [1.0, float("-inf")],
        [1.0, True],
    ],
)
def test_cosine_similarity_invalid_values(vector):
    with pytest.raises(ValueError):
        cosine_similarity(vector, [1.0, 0.0])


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
        filters={"document_type": "runbook"},
    )

    assert len(results) == 2

    assert all(
        item["document_type"] == "runbook"
        for item in results
    )


def test_local_search_nested_metadata_filter():
    chunks = [
        {
            "chunk_id": "chunk_1",
            "content": "Storage permissions",
            "metadata": {"document_type": "runbook"},
            "embedding": [1.0, 0.0],
        },
        {
            "chunk_id": "chunk_2",
            "content": "Delta optimization",
            "metadata": {"document_type": "documentation"},
            "embedding": [0.0, 1.0],
        },
    ]

    results = local_search(
        chunks=chunks,
        query_embedding=[1.0, 0.0],
        filters={"document_type": "runbook"},
    )

    assert len(results) == 1
    assert results[0]["chunk_id"] == "chunk_1"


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


def test_top_k_must_be_integer():
    with pytest.raises(ValueError):
        local_search(
            chunks=sample_chunks(),
            query_embedding=[1.0, 0.0, 0.0],
            top_k=2.5,
        )


def test_invalid_query_embedding():
    with pytest.raises(ValueError):
        local_search(
            chunks=sample_chunks(),
            query_embedding=[],
        )


def test_invalid_query_embedding_nan():
    with pytest.raises(ValueError):
        local_search(
            chunks=sample_chunks(),
            query_embedding=[1.0, float("nan")],
        )


def test_invalid_chunks_type():
    with pytest.raises(ValueError):
        local_search(
            chunks="invalid",
            query_embedding=[1.0, 0.0, 0.0],
        )


def test_invalid_chunk_type():
    with pytest.raises(ValueError):
        local_search(
            chunks=[None],
            query_embedding=[1.0, 0.0, 0.0],
        )


def test_invalid_stored_embedding_is_skipped():
    chunks = [
        {
            "chunk_id": "invalid",
            "embedding": [1.0, float("nan")],
        },
        {
            "chunk_id": "valid",
            "embedding": [1.0, 0.0],
        },
    ]

    results = local_search(
        chunks=chunks,
        query_embedding=[1.0, 0.0],
    )

    assert len(results) == 1
    assert results[0]["chunk_id"] == "valid"


def test_dimension_mismatch_stored_embedding_is_skipped():
    chunks = [
        {
            "chunk_id": "wrong_dimension",
            "embedding": [1.0, 0.0, 0.0],
        },
        {
            "chunk_id": "correct_dimension",
            "embedding": [1.0, 0.0],
        },
    ]

    results = local_search(
        chunks=chunks,
        query_embedding=[1.0, 0.0],
    )

    assert len(results) == 1
    assert results[0]["chunk_id"] == "correct_dimension"


def test_invalid_stored_embedding_does_not_break_search():
    chunks = [
        {
            "chunk_id": "missing_embedding",
        },
        {
            "chunk_id": "empty_embedding",
            "embedding": [],
        },
        {
            "chunk_id": "valid",
            "embedding": [1.0, 0.0],
        },
    ]

    results = local_search(
        chunks=chunks,
        query_embedding=[1.0, 0.0],
    )

    assert len(results) == 1
    assert results[0]["chunk_id"] == "valid"


def test_equal_scores_preserve_original_order():
    chunks = [
        {
            "chunk_id": "first",
            "embedding": [1.0, 0.0],
        },
        {
            "chunk_id": "second",
            "embedding": [1.0, 0.0],
        },
    ]

    results = local_search(
        chunks=chunks,
        query_embedding=[1.0, 0.0],
    )

    assert results[0]["chunk_id"] == "first"
    assert results[1]["chunk_id"] == "second"


def test_similarity_score_is_added():
    results = local_search(
        chunks=sample_chunks(),
        query_embedding=[1.0, 0.0, 0.0],
        top_k=1,
    )

    assert "similarity_score" in results[0]
    assert results[0]["similarity_score"] == pytest.approx(1.0)
