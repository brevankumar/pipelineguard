
from unittest.mock import Mock

import pytest

from pipelineguard.retrieval.databricks_search import (
    create_direct_access_index,
    get_search_index,
    search_chunks,
    upsert_chunks,
)


def sample_chunk():
    return {
        "chunk_id": "storage::chunk::0",
        "document_id": "storage",
        "source": "runbooks/storage.md",
        "document_type": "runbook",
        "chunk_index": 0,
        "total_chunks": 1,
        "content": "Unity Catalog storage credentials.",
        "embedding": [0.1, 0.2, 0.3],
    }


def test_create_direct_access_index():
    client = Mock()
    expected_index = Mock()

    client.create_direct_access_index.return_value = expected_index

    result = create_direct_access_index(
        client=client,
        endpoint_name="pipelineguard-endpoint",
        index_name="pipelineguard.gold.knowledge_index",
        embedding_dimension=3,
    )

    assert result is expected_index

    client.create_direct_access_index.assert_called_once()


def test_invalid_index_name():
    client = Mock()

    with pytest.raises(ValueError):
        create_direct_access_index(
            client=client,
            endpoint_name="pipelineguard-endpoint",
            index_name="knowledge_index",
            embedding_dimension=3,
        )


def test_get_search_index():
    client = Mock()
    expected_index = Mock()

    client.get_index.return_value = expected_index

    result = get_search_index(
        client=client,
        index_name="pipelineguard.gold.knowledge_index",
    )

    assert result is expected_index


def test_upsert_chunks():
    index = Mock()

    result = upsert_chunks(
        index=index,
        chunks=[sample_chunk()],
    )

    assert result is index.upsert.return_value

    records = index.upsert.call_args.kwargs["inputs"]

    assert len(records) == 1
    assert records[0]["id"] == "storage::chunk::0"
    assert records[0]["embedding"] == [0.1, 0.2, 0.3]


def test_empty_chunks():
    index = Mock()

    result = upsert_chunks(
        index=index,
        chunks=[],
    )

    assert result is None
    index.upsert.assert_not_called()


def test_search_chunks():
    index = Mock()

    expected_response = {"results": ["storage chunk"]}
    index.similarity_search.return_value = expected_response

    result = search_chunks(
        index=index,
        query_embedding=[0.1, 0.2, 0.3],
        num_results=5,
    )

    assert result == expected_response

    index.similarity_search.assert_called_once()

    arguments = index.similarity_search.call_args.kwargs

    assert arguments["query_vector"] == [0.1, 0.2, 0.3]
    assert arguments["num_results"] == 5


def test_invalid_query_embedding():
    index = Mock()

    with pytest.raises(ValueError):
        search_chunks(
            index=index,
            query_embedding=[],
        )


def test_invalid_result_count():
    index = Mock()

    with pytest.raises(ValueError):
        search_chunks(
            index=index,
            query_embedding=[0.1, 0.2],
            num_results=0,
        )
