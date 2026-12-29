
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
    incident_file: str | None = None,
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
    additional_files: list[str] | None = None,
) -> dict[str, int]:
    """
    Load, chunk, embed, and store PipelineGuard knowledge documents.

    Providers:
        databricks: Databricks embeddings and AI Search.
        ollama: Ollama embeddings and local SQLite storage.
    """

    # --------------------------------------------------
    # Step 1: Validate common inputs
    # --------------------------------------------------

    if not isinstance(runbooks_dir, str) or not runbooks_dir.strip():
        raise ValueError("runbooks_dir must be a non-empty string.")

    if not isinstance(docs_dir, str) or not docs_dir.strip():
        raise ValueError("docs_dir must be a non-empty string.")

    if incident_file is not None:
        if not isinstance(incident_file, str) or not incident_file.strip():
            raise ValueError(
                "incident_file must be a non-empty string when provided."
            )

    if provider not in ("databricks", "ollama"):
        raise ValueError(
            "provider must be either 'databricks' or 'ollama'."
        )

    if additional_files is not None:
        if not isinstance(additional_files, list) or not all(
            isinstance(path, str) and path.strip()
            for path in additional_files
        ):
            raise ValueError(
                "additional_files must be a list of non-empty strings."
            )

    if (
        not isinstance(chunk_size, int)
        or isinstance(chunk_size, bool)
        or chunk_size <= 0
    ):
        raise ValueError("chunk_size must be a positive integer.")

    if (
        not isinstance(chunk_overlap, int)
        or isinstance(chunk_overlap, bool)
        or chunk_overlap < 0
        or chunk_overlap >= chunk_size
    ):
        raise ValueError(
            "chunk_overlap must be a non-negative integer "
            "smaller than chunk_size."
        )

    # --------------------------------------------------
    # Step 2: Validate provider-specific inputs
    # --------------------------------------------------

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
            not isinstance(ollama_host, str) or not ollama_host.strip()
        ):
            raise ValueError(
                "ollama_host must be a non-empty string when provided."
            )

    # --------------------------------------------------
    # Step 3: Load documents
    # --------------------------------------------------

    documents = load_knowledge_documents(
        runbooks_dir=runbooks_dir,
        docs_dir=docs_dir,
        incident_file=incident_file,
        additional_files=additional_files,
    )

    documents_loaded = len(documents)

    if not documents:
        return _empty_ingestion_result()

    # --------------------------------------------------
    # Step 4: Validate canonical document schema
    # --------------------------------------------------

    required_fields = (
        "document_id",
        "source",
        "document_type",
        "content",
    )

    for index, document in enumerate(documents):
        if not isinstance(document, dict):
            raise ValueError(
                f"Document at index {index} must be a dictionary."
            )

        for field in required_fields:
            if field not in document:
                raise ValueError(
                    f"Loaded document at index {index} "
                    f"is missing required field: {field}"
                )

            if not isinstance(document[field], str) or not document[field].strip():
                raise ValueError(
                    f"Loaded document at index {index} "
                    f"has an empty or invalid field: {field}"
                )

    # --------------------------------------------------
    # Step 5: Chunk documents
    # --------------------------------------------------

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

    # --------------------------------------------------
    # Step 6: Generate embeddings
    # --------------------------------------------------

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

    if chunks_embedded != chunks_created:
        raise ValueError(
            f"Embedding count mismatch: created {chunks_created} chunks "
            f"but received {chunks_embedded} embedded chunks."
        )

    # --------------------------------------------------
    # Step 7: Store embedded chunks
    # --------------------------------------------------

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

    # --------------------------------------------------
    # Step 8: Validate storage result
    # --------------------------------------------------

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

    if chunks_upserted != chunks_embedded:
        raise ValueError(
            f"Storage count mismatch: embedded {chunks_embedded} chunks "
            f"but stored {chunks_upserted} chunks."
        )

    return {
        "documents_loaded": documents_loaded,
        "chunks_created": chunks_created,
        "chunks_embedded": chunks_embedded,
        "chunks_upserted": chunks_upserted,
    }
