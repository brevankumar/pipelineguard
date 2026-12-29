"""Provider-aware search over PipelineGuard knowledge sources."""

from typing import Any

from pipelineguard.agent.guardrails import (
    redact_sensitive_data,
    validate_user_input,
)
from pipelineguard.common.config import (
    DATABRICKS_AI_SEARCH_ENDPOINT,
    DATABRICKS_AI_SEARCH_INDEX,
    DATABRICKS_EMBEDDING_ENDPOINT,
    OLLAMA_EMBEDDING_MODEL,
    RETRIEVAL_PROVIDER,
    VECTOR_DB_PATH,
)
from pipelineguard.retrieval.databricks_search import (
    create_search_client,
    get_search_index,
)
from pipelineguard.retrieval.retriever import retrieve_chunks


def _field(value: object, name: str) -> object | None:
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)


def _normalize_databricks_results(response: object) -> list[dict[str, Any]]:
    result = _field(response, "result")
    data_array = _field(result, "data_array")
    if not isinstance(data_array, (list, tuple)):
        raise RuntimeError(
            "Databricks AI Search response did not contain result rows."
        )

    results: list[dict[str, Any]] = []
    for row_number, row in enumerate(data_array):
        if not isinstance(row, (list, tuple)) or len(row) not in (7, 8):
            raise RuntimeError(
                "Databricks AI Search returned a row that did not match "
                f"the knowledge index schema (row {row_number})."
            )

        chunk: dict[str, Any] = {
            "chunk_id": str(row[0]),
            "document_id": str(row[1]),
            "source": str(row[2]),
            "document_type": str(row[3]),
            "chunk_index": row[4],
            "total_chunks": row[5],
            "content": row[6],
        }
        if len(row) == 8 and row[7] is not None:
            chunk["similarity_score"] = float(row[7])
        results.append(chunk)

    return results


def _public_chunk(chunk: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "chunk_id",
        "document_id",
        "source",
        "document_type",
        "chunk_index",
        "total_chunks",
        "content",
        "similarity_score",
    )
    public_chunk = {
        field: chunk[field]
        for field in fields
        if field in chunk
    }
    if isinstance(public_chunk.get("content"), str):
        public_chunk["content"] = redact_sensitive_data(
            public_chunk["content"]
        )
    return public_chunk


def search_knowledge(
    query: str,
    top_k: int = 5,
    index: Any = None,
    search_client: Any = None,
) -> list[dict[str, Any]]:
    """Search local SQLite vectors or a configured Databricks AI Search index."""
    query = validate_user_input(query)
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise ValueError("top_k must be an integer between 1 and 20.")

    if RETRIEVAL_PROVIDER == "ollama":
        chunks = retrieve_chunks(
            query=query,
            provider="ollama",
            top_k=top_k,
            embedding_model=OLLAMA_EMBEDDING_MODEL,
            vector_db_path=VECTOR_DB_PATH,
        )
        return [_public_chunk(chunk) for chunk in chunks]

    if RETRIEVAL_PROVIDER != "databricks":
        raise ValueError(
            f"Unsupported RETRIEVAL_PROVIDER: {RETRIEVAL_PROVIDER}"
        )

    if not DATABRICKS_AI_SEARCH_INDEX or not DATABRICKS_AI_SEARCH_ENDPOINT:
        raise ValueError(
            "DATABRICKS_AI_SEARCH_INDEX and "
            "DATABRICKS_AI_SEARCH_ENDPOINT are required when "
            "RETRIEVAL_PROVIDER=databricks."
        )

    if index is None:
        client = search_client or create_search_client()
        index = get_search_index(
            client=client,
            endpoint_name=DATABRICKS_AI_SEARCH_ENDPOINT,
            index_name=DATABRICKS_AI_SEARCH_INDEX,
        )

    response = retrieve_chunks(
        query=query,
        provider="databricks",
        top_k=top_k,
        index=index,
        embedding_endpoint=DATABRICKS_EMBEDDING_ENDPOINT,
    )
    return [
        _public_chunk(chunk)
        for chunk in _normalize_databricks_results(response)
    ]
