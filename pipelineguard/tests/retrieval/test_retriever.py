
from unittest.mock import Mock, patch

import pytest

from pipelineguard.retrieval.retriever import retrieve_chunks


@patch("pipelineguard.retrieval.retriever.search_chunks")
@patch("pipelineguard.retrieval.retriever.embed_query")
def test_retrieve_chunks_success(mock_embed, mock_search):
    query_embedding = [0.1, 0.2, 0.3]
    search_results = {
        "result": {
            "data_array": [
                ["chunk-1", "Unity Catalog permissions"]
            ]
        }
    }

    mock_embed.return_value = query_embedding
    mock_search.return_value = search_results

    index = Mock()

    result = retrieve_chunks(
        query="Why is my Databricks job failing?",
        index=index,
        top_k=5,
    )

    assert result == search_results

    mock_embed.assert_called_once()
    mock_search.assert_called_once_with(
        index=index,
        query_embedding=query_embedding,
        num_results=5,
        filters=None,
    )


@patch("pipelineguard.retrieval.retriever.search_chunks")
@patch("pipelineguard.retrieval.retriever.embed_query")
def test_retrieve_chunks_with_custom_top_k(mock_embed, mock_search):
    mock_embed.return_value = [0.1, 0.2]
    mock_search.return_value = {"results": []}

    result = retrieve_chunks(
        query="Explain Delta Lake",
        index=Mock(),
        top_k=3,
    )

    assert result == {"results": []}

    mock_search.assert_called_once_with(
        index=mock_search.call_args.kwargs["index"],
        query_embedding=[0.1, 0.2],
        num_results=3,
        filters=None,
    )


@patch("pipelineguard.retrieval.retriever.search_chunks")
@patch("pipelineguard.retrieval.retriever.embed_query")
def test_retrieve_chunks_with_filters(mock_embed, mock_search):
    mock_embed.return_value = [0.1, 0.2]
    mock_search.return_value = {"results": []}

    filters = {"document_type": "runbook"}
    index = Mock()

    retrieve_chunks(
        query="Explain Unity Catalog",
        index=index,
        filters=filters,
    )

    mock_search.assert_called_once_with(
        index=index,
        query_embedding=[0.1, 0.2],
        num_results=5,
        filters=filters,
    )


@pytest.mark.parametrize(
    "query",
    ["", "   ", None],
)
def test_retrieve_chunks_rejects_empty_query(query):
    with pytest.raises(ValueError, match="non-empty string"):
        retrieve_chunks(
            query=query,
            index=Mock(),
        )


@pytest.mark.parametrize(
    "top_k",
    [0, -1, 1.5, True],
)
def test_retrieve_chunks_rejects_invalid_top_k(top_k):
    with pytest.raises(ValueError, match="positive integer"):
        retrieve_chunks(
            query="Explain Databricks",
            index=Mock(),
            top_k=top_k,
        )


@patch("pipelineguard.retrieval.retriever.search_chunks")
@patch("pipelineguard.retrieval.retriever.embed_query")
def test_retrieve_chunks_passes_embedding_client(
    mock_embed,
    mock_search,
):
    embedding_client = Mock()
    mock_embed.return_value = [0.1, 0.2]
    mock_search.return_value = {"results": []}

    retrieve_chunks(
        query="Explain Delta Lake",
        index=Mock(),
        embedding_client=embedding_client,
    )

    assert mock_embed.call_args.kwargs["client"] is embedding_client
