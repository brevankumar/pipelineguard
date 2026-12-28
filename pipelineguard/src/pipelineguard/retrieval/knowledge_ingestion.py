
from typing import Any

from pipelineguard.retrieval.chunking import chunk_documents
from pipelineguard.retrieval.document_loader import load_knowledge_documents

from pipelineguard.retrieval.embeddings import (
    DEFAULT_EMBEDDING_ENDPOINT,
    DEFAULT_OLLAMA_EMBEDDING_MODEL,
    embed_chunks,
    embed_chunks_ollama,
)

from pipelineguard.retrieval.databricks_search import upsert_chunks

from pipelineguard.retrieval.local_vector_store import (
    upsert_chunks as upsert_local_chunks,
)


def _empty_ingestion_result(
    documents_loaded: int = 0,
    chunks_created: int = 0,
    chunks_embedded: int = 0,
) -> dict[str, int]:
    """Create a consistent ingestion result."""

    return {
        "documents_loaded": documents_loaded,
        "chunks_created": chunks_created,
        "chunks_embedded": chunks_embedded,
        "chunks_upserted": 0,
    }


def ingest_knowledge_base(
    runbooks_dir: str,
    docs_dir: str,
    incident_file: str,
    index: Any = None,
    embedding_endpoint: str = DEFAULT_EMBEDDING_ENDPOINT,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    embedding_client: Any = None,
    provider: str = "databricks",
    vector_db_path: str | None = None,
    ollama_embedding_model: str = DEFAULT_OLLAMA_EMBEDDING_MODEL,
    ollama_host: str | None = None,
    ollama_client: Any = None,
) -> dict[str, int]:
    """
    Load, chunk, embed, and store approved PipelineGuard
    knowledge documents.

    Supported providers:
        databricks: Databricks embeddings + Databricks AI Search.
        ollama: Ollama embeddings + local SQLite vector store.

    Args:
        runbooks_dir: Directory containing runbook Markdown files.
        docs_dir: Directory containing documentation Markdown files.
        incident_file: Path to approved incident JSON.
        index: Existing Databricks AI Search index handle.
        embedding_endpoint: Databricks embedding endpoint.
        chunk_size: Maximum characters per chunk.
        chunk_overlap: Number of overlapping characters.
        embedding_client: Optional Databricks embedding client.
        provider: Ingestion backend to use.
        vector_db_path: Optional SQLite database path.
        ollama_embedding_model: Ollama embedding model.
        ollama_host: Optional Ollama server URL.
        ollama_client: Optional injected Ollama client.

    Returns:
        Dictionary containing ingestion counts.
    """

    # Step 1: Validate common inputs.

    if not runbooks_dir or not isinstance(runbooks_dir, str):
        raise ValueError("runbooks_dir must be a non-empty string.")

    if not docs_dir or not isinstance(docs_dir, str):
        raise ValueError("docs_dir must be a non-empty string.")

    if not incident_file or not isinstance(incident_file, str):
        raise ValueError("incident_file must be a non-empty string.")

    if provider not in ("databricks", "ollama"):
        raise ValueError(
            "provider must be either 'databricks' or 'ollama'."
        )

    # Step 2: Validate provider-specific inputs.

    if provider == "databricks":
        if index is None:
            raise ValueError(
                "A valid Databricks AI Search index is required."
            )

        if (
            not isinstance(embedding_endpoint, str)
            or not embedding_endpoint.strip()
        ):
            raise ValueError(
                "embedding_endpoint must be a non-empty string."
            )

    if provider == "ollama":
        if (
            not isinstance(ollama_embedding_model, str)
            or not ollama_embedding_model.strip()
        ):
            raise ValueError(
                "ollama_embedding_model must be a non-empty string."
            )

        if ollama_host is not None and (
            not isinstance(ollama_host, str)
            or not ollama_host.strip()
        ):
            raise ValueError(
                "ollama_host must be a non-empty string when provided."
            )

    # Step 3: Load approved knowledge documents.

    documents = load_knowledge_documents(
        runbooks_dir=runbooks_dir,
        docs_dir=docs_dir,
        incident_file=incident_file,
    )

    documents_loaded = len(documents)

    if not documents:
        return _empty_ingestion_result()

    # Step 4: Split documents into chunks.

    chunks = chunk_documents(
        documents=documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    chunks_created = len(chunks)

    if not chunks:
        return _empty_ingestion_result(
            documents_loaded=documents_loaded,
        )

    # Step 5: Generate embeddings using the selected provider.

    if provider == "databricks":
        embedded_chunks = embed_chunks(
            chunks=chunks,
            endpoint_name=embedding_endpoint,
            client=embedding_client,
        )

    else:
        embedded_chunks = embed_chunks_ollama(
            chunks=chunks,
            model_name=ollama_embedding_model,
            host=ollama_host,
            client=ollama_client,
        )

    chunks_embedded = len(embedded_chunks)

    if not embedded_chunks:
        return _empty_ingestion_result(
            documents_loaded=documents_loaded,
            chunks_created=chunks_created,
        )

    # Step 6: Store embedded chunks in the selected vector store.

    if provider == "databricks":
        upsert_result = upsert_chunks(
            index=index,
            chunks=embedded_chunks,
        )

    else:
        upsert_result = upsert_local_chunks(
            chunks=embedded_chunks,
            embedding_model=ollama_embedding_model,
            db_path=vector_db_path,
        )

    # Step 7: Validate storage result.

    if upsert_result is None:
        chunks_upserted = chunks_embedded

    elif (
        isinstance(upsert_result, int)
        and not isinstance(upsert_result, bool)
        and upsert_result >= 0
    ):
        chunks_upserted = upsert_result

    else:
        raise ValueError(
            "upsert_chunks must return a non-negative integer or None."
        )

    return {
        "documents_loaded": documents_loaded,
        "chunks_created": chunks_created,
        "chunks_embedded": chunks_embedded,
        "chunks_upserted": chunks_upserted,
    }
