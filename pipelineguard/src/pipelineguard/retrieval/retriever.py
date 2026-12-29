
from typing import Any

from pipelineguard.retrieval.embeddings import (
    DEFAULT_EMBEDDING_ENDPOINT,
    embed_query,
    embed_query_ollama,
)

from pipelineguard.retrieval.databricks_search import search_chunks
from pipelineguard.retrieval.local_search import local_search

from pipelineguard.retrieval.local_vector_store import load_chunks


def _validate_retrieval_inputs(
    query: str,
    top_k: int,
    filters: dict[str, Any] | None,
) -> str:
    """Validate common retrieval inputs."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must be a non-empty string.")

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):
        raise ValueError("top_k must be a positive integer.")

    if filters is not None and not isinstance(filters, dict):
        raise ValueError("filters must be a dictionary or None.")

    return query.strip()


def retrieve_chunks_databricks(
    query: str,
    index: Any,
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
    embedding_endpoint: str = DEFAULT_EMBEDDING_ENDPOINT,
    embedding_client: Any = None,
) -> Any:
    """
    Retrieve knowledge chunks using Databricks embeddings
    and Databricks AI Search.
    """

    query = _validate_retrieval_inputs(
        query=query,
        top_k=top_k,
        filters=filters,
    )

    if index is None:
        raise ValueError(
            "A valid Databricks AI Search index is required."
        )

    query_embedding = embed_query(
        query=query,
        endpoint_name=embedding_endpoint,
        client=embedding_client,
    )

    return search_chunks(
        index=index,
        query_embedding=query_embedding,
        num_results=top_k,
        filters=filters,
    )


def retrieve_chunks_local(
    query: str,
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
    embedding_model: str | None = None,
    embedding_host: str | None = None,
    embedding_client: Any = None,
    db_path: str | None = None,
    chunks: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve knowledge chunks using Ollama embeddings,
    SQLite vector storage, and local cosine similarity.

    Args:
        query: User's question.
        top_k: Maximum number of results.
        filters: Optional metadata filters.
        embedding_model: Ollama embedding model.
        embedding_host: Ollama server URL.
        embedding_client: Optional injected Ollama client.
        db_path: SQLite database path.
        chunks: Optional preloaded chunks, useful for testing.

    Returns:
        Relevant chunks ordered by similarity.
    """

    query = _validate_retrieval_inputs(
        query=query,
        top_k=top_k,
        filters=filters,
    )

    # Step 1: Load persisted chunks from SQLite.
    if chunks is None:
        chunks = load_chunks(
            db_path=db_path,
        )

    if not isinstance(chunks, list):
        raise ValueError("chunks must be a list.")

    if not chunks:
        return []

    # Step 2: Verify embedding model consistency.
    stored_models = {
        chunk.get("embedding_model")
        for chunk in chunks
        if chunk.get("embedding_model") is not None
    }

    if embedding_model is not None and stored_models:
        if stored_models != {embedding_model}:
            raise ValueError(
                "Stored embeddings were generated using a different "
                "embedding model. Re-ingest the knowledge base using "
                "the selected embedding model."
            )

    if len(stored_models) > 1:
        raise ValueError(
            "The vector store contains embeddings from multiple models. "
            "Use a consistent embedding model for retrieval."
        )

    # Step 3: Generate the question embedding using Ollama.
    query_embedding = embed_query_ollama(
        query=query,
        model_name=embedding_model,
        host=embedding_host,
        client=embedding_client,
    )

    # Step 4: Search using existing cosine similarity logic.
    return local_search(
        chunks=chunks,
        query_embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )


def retrieve_chunks(
    query: str,
    provider: str = "databricks",
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
    index: Any = None,
    chunks: list[dict[str, Any]] | None = None,
    embedding_endpoint: str = DEFAULT_EMBEDDING_ENDPOINT,
    embedding_client: Any = None,
    embedding_model: str | None = None,
    embedding_host: str | None = None,
    vector_db_path: str | None = None,
) -> Any:
    """
    Retrieve knowledge chunks using the selected provider.

    Supported providers:
        databricks: Databricks embeddings and AI Search.
        ollama: Ollama embeddings, SQLite, and local search.
    """

    if provider == "databricks":
        return retrieve_chunks_databricks(
            query=query,
            index=index,
            top_k=top_k,
            filters=filters,
            embedding_endpoint=embedding_endpoint,
            embedding_client=embedding_client,
        )

    if provider == "ollama":
        return retrieve_chunks_local(
            query=query,
            top_k=top_k,
            filters=filters,
            embedding_model=embedding_model,
            embedding_host=embedding_host,
            embedding_client=embedding_client,
            db_path=vector_db_path,
            chunks=chunks,
        )

    raise ValueError(
        "Unsupported provider. Choose 'databricks' or 'ollama'."
    )
