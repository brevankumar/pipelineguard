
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


# Gold aggregate columns are measures, not record identity.
def _is_measure_column(column: str) -> bool:
    return (
        column == "count"
        or column.startswith("total_")
        or column.startswith("failed_")
        or column.startswith("successful_")
        or column.startswith("avg_")
    )


def _get_dimension_columns(columns: list[str]) -> list[str]:
    """Return grouping dimensions, excluding aggregate measures."""
    return [
        column
        for column in columns
        if not _is_measure_column(column)
    ]


def _create_gold_document(
    dataset: str,
    row: dict[str, Any],
    dimension_columns: list[str],
) -> dict[str, Any]:
    """Convert one Gold aggregate row into a stable document."""

    dimensions = {
        column: row[column]
        for column in dimension_columns
    }

    # A dataset-level aggregate has no grouping dimensions.
    identity = (
        json.dumps(
            dimensions,
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )
        if dimensions
        else "all"
    )

    record_hash = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:20]

    document_id = f"gold::{dataset}::{record_hash}"

    content = "\n".join([
        f"Gold dataset: {dataset}",
        "Aggregated record:",
        *[
            f"{column}: {value}"
            for column, value in row.items()
        ],
    ])

    return {
        "document_id": document_id,
        "source": f"gold/{dataset}",
        "document_type": "gold_aggregate",
        "content": content,
        "metadata": {
            "source_type": "delta",
            "layer": "gold",
            "dataset": dataset,
            "dimensions": dimensions,
        },
    }


def ingest_gold_tables(
    spark: SparkSession,
    gold_root: str = "data/lakehouse/gold",
    vector_db_path: str = "resources/pipelineguard_vectors.db",
    embedding_model: str = DEFAULT_OLLAMA_EMBEDDING_MODEL,
    ollama_host: str | None = None,
    batch_size: int = 128,
) -> dict[str, int]:
    """
    Append Gold Delta aggregates to the existing local vector store.

    Existing Markdown chunks are not reloaded, deleted, or re-embedded.
    Stable Gold document IDs make repeated ingestion idempotent.
    """

    root = Path(gold_root)

    if not root.is_dir():
        raise FileNotFoundError(
            f"Gold directory not found: {root}"
        )

    if batch_size <= 0:
        raise ValueError("batch_size must be positive.")

    documents = []

    # Each dataset is an independent Delta table.
    for table_path in sorted(root.iterdir()):

        if not table_path.is_dir():
            continue

        if not (table_path / "_delta_log").is_dir():
            continue

        dataset = table_path.name

        print(f"Reading Gold dataset: {dataset}")

        df = (
            spark.read
            .format("delta")
            .load(str(table_path))
        )

        dimension_columns = _get_dimension_columns(
            df.columns
        )

        for spark_row in df.toLocalIterator():

            row = spark_row.asDict(recursive=True)

            document = _create_gold_document(
                dataset=dataset,
                row=row,
                dimension_columns=dimension_columns,
            )

            documents.append(document)

    if not documents:
        print("No Gold records found.")
        return {
            "datasets_processed": 0,
            "documents_created": 0,
            "chunks_created": 0,
            "chunks_embedded": 0,
            "chunks_upserted": 0,
        }

    chunks = chunk_documents(
        documents=documents,
        chunk_size=1000,
        chunk_overlap=150,
    )

    total_embedded = 0
    total_upserted = 0

    # Embed and upsert in batches.
    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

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
            "Gold chunks."
        )

    result = {
        "datasets_processed": len({
            document["metadata"]["dataset"]
            for document in documents
        }),
        "documents_created": len(documents),
        "chunks_created": len(chunks),
        "chunks_embedded": total_embedded,
        "chunks_upserted": total_upserted,
    }

    print("\nGold ingestion completed:")
    print(json.dumps(result, indent=4))

    return result
