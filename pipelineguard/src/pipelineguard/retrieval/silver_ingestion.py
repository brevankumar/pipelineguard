
import hashlib
import json
from pathlib import Path
from typing import Any

from pyspark.sql import SparkSession

from pipelineguard.retrieval.chunking import chunk_documents
from pipelineguard.retrieval.embeddings import (
    DEFAULT_OLLAMA_EMBEDDING_MODEL,
    embed_chunks_ollama,
)
from pipelineguard.retrieval.local_vector_store import (
    upsert_chunks as upsert_local_chunks,
)


def _create_silver_document(
    dataset: str,
    row: dict[str, Any],
) -> dict[str, Any]:
    """
    Convert one Silver record into a deterministic document.

    The complete row is used to generate a stable record hash.
    """

    identity = json.dumps(
        row,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )

    record_hash = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:20]

    document_id = f"silver::{dataset}::{record_hash}"

    content = "\n".join([
        f"Silver dataset: {dataset}",
        "Record:",
        *[
            f"{column}: {value}"
            for column, value in row.items()
        ],
    ])

    return {
        "document_id": document_id,
        "source": f"silver/{dataset}",
        "document_type": "silver_record",
        "content": content,
        "metadata": {
            "source_type": "delta",
            "layer": "silver",
            "dataset": dataset,
            "record_hash": record_hash,
        },
    }


def ingest_silver_tables(
    spark: SparkSession,
    silver_root: str = "data/lakehouse/silver",
    vector_db_path: str = "resources/pipelineguard_vectors.db",
    embedding_model: str = DEFAULT_OLLAMA_EMBEDDING_MODEL,
    ollama_host: str | None = None,
    batch_size: int = 128,
) -> dict[str, int]:
    """
    Append Silver Delta records to the existing local vector store.

    Features:
    - Reads individual Silver Delta tables.
    - Converts each Silver row into a document.
    - Generates deterministic document IDs.
    - Chunks and embeds documents using Ollama.
    - Upserts embeddings into the existing SQLite database.
    - Preserves existing Markdown and Gold embeddings.
    - Supports repeatable ingestion of unchanged records.
    """

    root = Path(silver_root)

    if not root.is_dir():
        raise FileNotFoundError(
            f"Silver directory not found: {root}"
        )

    if batch_size <= 0:
        raise ValueError(
            "batch_size must be positive."
        )

    if not embedding_model:
        raise ValueError(
            "Embedding model must not be empty."
        )

    documents = []
    datasets_processed = 0

    # -----------------------------------------------------
    # 1. DISCOVER SILVER DELTA TABLES
    # -----------------------------------------------------

    silver_tables = sorted(
        table_path
        for table_path in root.iterdir()
        if table_path.is_dir()
        and (table_path / "_delta_log").is_dir()
    )

    if not silver_tables:
        print(f"No Silver Delta tables found in: {root}")

        return {
            "datasets_processed": 0,
            "documents_created": 0,
            "chunks_created": 0,
            "chunks_embedded": 0,
            "chunks_upserted": 0,
        }

    # -----------------------------------------------------
    # 2. READ SILVER TABLES AND CREATE DOCUMENTS
    # -----------------------------------------------------

    for table_path in silver_tables:

        dataset = table_path.name

        print(f"\nReading Silver dataset: {dataset}")

        df = (
            spark.read
            .format("delta")
            .load(str(table_path))
        )

        datasets_processed += 1

        dataset_documents = 0

        for spark_row in df.toLocalIterator():

            row = spark_row.asDict(recursive=True)

            document = _create_silver_document(
                dataset=dataset,
                row=row,
            )

            documents.append(document)
            dataset_documents += 1

        print(
            f"Silver dataset {dataset}: "
            f"{dataset_documents} documents created."
        )

    # -----------------------------------------------------
    # 3. HANDLE EMPTY SILVER TABLES
    # -----------------------------------------------------

    if not documents:

        print("No Silver records found.")

        return {
            "datasets_processed": datasets_processed,
            "documents_created": 0,
            "chunks_created": 0,
            "chunks_embedded": 0,
            "chunks_upserted": 0,
        }

    # -----------------------------------------------------
    # 4. CHUNK SILVER DOCUMENTS
    # -----------------------------------------------------

    chunks = chunk_documents(
        documents=documents,
        chunk_size=1000,
        chunk_overlap=150,
    )

    if not chunks:

        print("No Silver chunks generated.")

        return {
            "datasets_processed": datasets_processed,
            "documents_created": len(documents),
            "chunks_created": 0,
            "chunks_embedded": 0,
            "chunks_upserted": 0,
        }

    print(
        f"\nSilver documents created: {len(documents)}"
    )

    print(
        f"Silver chunks created: {len(chunks)}"
    )

    # -----------------------------------------------------
    # 5. EMBED AND UPSERT IN BATCHES
    # -----------------------------------------------------

    total_embedded = 0
    total_upserted = 0

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        batch_number = (start // batch_size) + 1
        total_batches = (
            len(chunks) + batch_size - 1
        ) // batch_size

        print(
            f"\nEmbedding Silver batch "
            f"{batch_number}/{total_batches}"
        )

        embedded_chunks = embed_chunks_ollama(
            chunks=batch,
            model_name=embedding_model,
            host=ollama_host,
        )

        if len(embedded_chunks) != len(batch):
            raise ValueError(
                "Embedding count does not match chunk count."
            )

        stored = upsert_local_chunks(
            chunks=embedded_chunks,
            embedding_model=embedding_model,
            db_path=vector_db_path,
        )

        total_embedded += len(embedded_chunks)
        total_upserted += stored

        print(
            f"Processed {total_upserted}/{len(chunks)} "
            "Silver chunks."
        )

    # -----------------------------------------------------
    # 6. RETURN INGESTION STATISTICS
    # -----------------------------------------------------

    result = {
        "datasets_processed": datasets_processed,
        "documents_created": len(documents),
        "chunks_created": len(chunks),
        "chunks_embedded": total_embedded,
        "chunks_upserted": total_upserted,
    }

    print("\nSilver ingestion completed:")
    print(json.dumps(result, indent=4))

    return result
