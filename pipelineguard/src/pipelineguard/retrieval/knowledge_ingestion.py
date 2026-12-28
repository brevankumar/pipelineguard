
from typing import Any

from pipelineguard.retrieval.chunking import chunk_documents
from pipelineguard.retrieval.document_loader import load_knowledge_documents
from pipelineguard.retrieval.embeddings import (
    DEFAULT_EMBEDDING_ENDPOINT,
    embed_chunks,
)
from pipelineguard.retrieval.databricks_search import upsert_chunks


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
    index: Any,
    embedding_endpoint: str = DEFAULT_EMBEDDING_ENDPOINT,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    embedding_client: Any = None,
) -> dict[str, int]:
    """
    Load, chunk, embed, and index approved PipelineGuard knowledge documents.

    The Databricks AI Search index must already exist.

    Args:
        runbooks_dir: Directory containing runbook Markdown files.
        docs_dir: Directory containing documentation Markdown files.
        incident_file: Path to approved incident JSON.
        index: Existing Databricks AI Search index handle.
        embedding_endpoint: Databricks embedding serving endpoint.
        chunk_size: Maximum characters per chunk.
        chunk_overlap: Number of overlapping characters.
        embedding_client: Optional injected embedding client for testing.

    Returns:
        Dictionary containing ingestion counts.
    """

    # Validate required inputs.
    if not runbooks_dir or not isinstance(runbooks_dir, str):
        raise ValueError("runbooks_dir must be a non-empty string.")

    if not docs_dir or not isinstance(docs_dir, str):
        raise ValueError("docs_dir must be a non-empty string.")

    if not incident_file or not isinstance(incident_file, str):
        raise ValueError("incident_file must be a non-empty string.")

    if index is None:
        raise ValueError("A valid Databricks AI Search index is required.")

    if not embedding_endpoint or not isinstance(embedding_endpoint, str):
        raise ValueError("embedding_endpoint must be a non-empty string.")

    # Step 1: Load approved knowledge documents.
    documents = load_knowledge_documents(
        runbooks_dir=runbooks_dir,
        docs_dir=docs_dir,
        incident_file=incident_file,
    )

    documents_loaded = len(documents)

    if not documents:
        return _empty_ingestion_result()

    # Step 2: Split documents into chunks.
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

    # Step 3: Generate Databricks embeddings.
    embedded_chunks = embed_chunks(
        chunks=chunks,
        endpoint_name=embedding_endpoint,
        client=embedding_client,
    )

    chunks_embedded = len(embedded_chunks)

    if not embedded_chunks:
        return _empty_ingestion_result(
            documents_loaded=documents_loaded,
            chunks_created=chunks_created,
        )

    # Step 4: Store embedded chunks in Databricks AI Search.
    upsert_result = upsert_chunks(
        index=index,
        chunks=embedded_chunks,
    )

    # Handle upsert functions returning either a count or None.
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
