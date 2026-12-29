from unittest.mock import Mock

from pipelineguard.retrieval import knowledge_search


def test_local_search_results_do_not_include_embeddings(monkeypatch):
    monkeypatch.setattr(knowledge_search, "RETRIEVAL_PROVIDER", "ollama")
    monkeypatch.setattr(
        knowledge_search,
        "retrieve_chunks",
        lambda **kwargs: [
            {
                "chunk_id": "chunk-1",
                "document_id": "doc-1",
                "source": "runbooks/delta.md",
                "document_type": "runbook",
                "content": "Check the transaction log.",
                "embedding": [0.1, 0.2],
                "similarity_score": 0.9,
            }
        ],
    )

    result = knowledge_search.search_knowledge("Delta Lake", top_k=3)

    assert result[0]["content"] == "Check the transaction log."
    assert result[0]["similarity_score"] == 0.9
    assert "embedding" not in result[0]


def test_databricks_results_are_normalized(monkeypatch):
    monkeypatch.setattr(knowledge_search, "RETRIEVAL_PROVIDER", "databricks")
    monkeypatch.setattr(
        knowledge_search,
        "DATABRICKS_AI_SEARCH_INDEX",
        "main.gold.knowledge",
    )
    monkeypatch.setattr(
        knowledge_search,
        "DATABRICKS_AI_SEARCH_ENDPOINT",
        "knowledge-endpoint",
    )
    monkeypatch.setattr(
        knowledge_search,
        "retrieve_chunks",
        lambda **kwargs: {
            "result": {
                "data_array": [
                    [
                        "chunk-1",
                        "doc-1",
                        "runbooks/delta.md",
                        "runbook",
                        0,
                        1,
                        "Check the transaction log.",
                        0.87,
                    ]
                ]
            }
        },
    )
    index = Mock()

    result = knowledge_search.search_knowledge(
        "Delta Lake",
        index=index,
    )

    assert result == [
        {
            "chunk_id": "chunk-1",
            "document_id": "doc-1",
            "source": "runbooks/delta.md",
            "document_type": "runbook",
            "chunk_index": 0,
            "total_chunks": 1,
            "content": "Check the transaction log.",
            "similarity_score": 0.87,
        }
    ]


def test_databricks_search_requires_configured_index(monkeypatch):
    monkeypatch.setattr(knowledge_search, "RETRIEVAL_PROVIDER", "databricks")
    monkeypatch.setattr(knowledge_search, "DATABRICKS_AI_SEARCH_INDEX", "")
    monkeypatch.setattr(knowledge_search, "DATABRICKS_AI_SEARCH_ENDPOINT", "")

    try:
        knowledge_search.search_knowledge("Delta Lake")
    except ValueError as exc:
        assert "DATABRICKS_AI_SEARCH_INDEX" in str(exc)
    else:
        raise AssertionError("Missing Databricks index configuration was accepted.")
