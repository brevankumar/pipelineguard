
"""SQLite vector storage backend for PipelineGuard."""

import json
import math
import os
import sqlite3
from pathlib import Path
from typing import Any

# =========================================================
# DEFAULT CONFIGURATION
# =========================================================

DEFAULT_DB_PATH = os.getenv(
    "PIPELINEGUARD_VECTOR_DB",
    "resources/pipelineguard_vectors.db",
)


# =========================================================
# DATABASE SCHEMA
# =========================================================

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    chunk_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    source TEXT NOT NULL,
    document_type TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    total_chunks INTEGER NOT NULL,
    content TEXT NOT NULL,
    metadata TEXT NOT NULL,
    embedding TEXT NOT NULL,
    embedding_model TEXT
);
"""

CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_document_id
ON knowledge_chunks(document_id);
"""


# =========================================================
# DATABASE CONNECTION
# =========================================================

def _get_db_path(
    db_path: str | Path | None = None,
) -> Path:
    """
    Resolve the SQLite database path.

    Creates the parent directory when necessary.

    In-memory databases are unsupported because this module
    creates separate SQLite connections for each operation.
    """

    raw_path = (
        db_path
        if db_path is not None
        else DEFAULT_DB_PATH
    )

    if not isinstance(raw_path, (str, Path)):
        raise ValueError("db_path must be a string or Path.")

    if not str(raw_path).strip():
        raise ValueError("db_path cannot be empty.")

    if str(raw_path) == ":memory:":
        raise ValueError(
            "In-memory SQLite databases are not supported. "
            "Use a file-backed database path."
        )

    path = Path(raw_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    return path


def _get_connection(
    db_path: str | Path | None = None,
) -> sqlite3.Connection:
    """
    Create a SQLite database connection.
    """

    path = _get_db_path(db_path)

    return sqlite3.connect(str(path))


def initialize_vector_store(
    db_path: str | Path | None = None,
) -> None:
    """
    Initialize the SQLite vector store.

    Creates the knowledge_chunks table and its indexes.
    """

    with _get_connection(db_path) as connection:
        connection.execute(CREATE_TABLE_SQL)
        connection.execute(CREATE_INDEX_SQL)


# =========================================================
# DATA VALIDATION AND SERIALIZATION
# =========================================================

def _validate_embedding(
    embedding: Any,
    chunk_index: int,
) -> list[float]:
    """
    Validate and normalize an embedding vector.
    """

    if not isinstance(embedding, (list, tuple)) or not embedding:
        raise ValueError(
            f"Chunk at index {chunk_index} has an invalid embedding."
        )

    if any(
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        for value in embedding
    ):
        raise ValueError(
            f"Chunk at index {chunk_index} contains invalid embedding values."
        )

    return [
        float(value)
        for value in embedding
    ]


def _serialize_metadata(
    metadata: Any,
    chunk_index: int,
) -> str:
    """
    Serialize chunk metadata into JSON.
    """

    if metadata is None:
        metadata = {}

    if not isinstance(metadata, dict):
        raise ValueError(
            f"Chunk at index {chunk_index} has invalid metadata."
        )

    try:
        return json.dumps(
            metadata,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Chunk at index {chunk_index} metadata is not JSON serializable."
        ) from exc


def _prepare_chunk(
    chunk: dict[str, Any],
    index: int,
    embedding_model: str | None = None,
) -> tuple[Any, ...]:
    """
    Validate and prepare a chunk for SQLite insertion.
    """

    if not isinstance(chunk, dict):
        raise ValueError(
            f"Chunk at index {index} must be a dictionary."
        )

    required_fields = (
        "chunk_id",
        "document_id",
        "source",
        "document_type",
        "chunk_index",
        "total_chunks",
        "content",
        "embedding",
    )

    for field in required_fields:
        if field not in chunk:
            raise ValueError(
                f"Chunk at index {index} is missing field: {field}"
            )

    string_fields = (
        "chunk_id",
        "document_id",
        "source",
        "document_type",
    )

    for field in string_fields:
        value = chunk[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Chunk at index {index} has an invalid {field}."
            )

    if not isinstance(chunk["content"], str):
        raise ValueError(
            f"Chunk at index {index} content must be a string."
        )

    integer_fields = (
        "chunk_index",
        "total_chunks",
    )

    for field in integer_fields:
        value = chunk[field]

        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(
                f"Chunk at index {index} {field} must be an integer."
            )

        if value < 0:
            raise ValueError(
                f"Chunk at index {index} {field} cannot be negative."
            )

    embedding = _validate_embedding(
        chunk["embedding"],
        index,
    )

    metadata = _serialize_metadata(
        chunk.get("metadata", {}),
        index,
    )

    embedding_json = json.dumps(
        embedding,
        allow_nan=False,
    )

    return (
        chunk["chunk_id"],
        chunk["document_id"],
        chunk["source"],
        chunk["document_type"],
        chunk["chunk_index"],
        chunk["total_chunks"],
        chunk["content"],
        metadata,
        embedding_json,
        embedding_model,
    )


# =========================================================
# INSERT AND UPDATE OPERATIONS
# =========================================================

def upsert_chunks(
    chunks: list[dict[str, Any]],
    embedding_model: str | None = None,
    db_path: str | Path | None = None,
) -> int:
    """
    Insert new chunks or update existing chunks.

    Uses chunk_id as the primary key.

    Returns:
        Number of chunks processed.
    """

    if not isinstance(chunks, list):
        raise ValueError("chunks must be a list.")

    if not chunks:
        return 0

    if embedding_model is not None and (
        not isinstance(embedding_model, str)
        or not embedding_model.strip()
    ):
        raise ValueError(
            "embedding_model must be a non-empty string."
        )

    records = [
        _prepare_chunk(
            chunk=chunk,
            index=index,
            embedding_model=embedding_model,
        )
        for index, chunk in enumerate(chunks)
    ]

    initialize_vector_store(db_path)

    sql = """
    INSERT INTO knowledge_chunks (
        chunk_id,
        document_id,
        source,
        document_type,
        chunk_index,
        total_chunks,
        content,
        metadata,
        embedding,
        embedding_model
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(chunk_id) DO UPDATE SET
        document_id = excluded.document_id,
        source = excluded.source,
        document_type = excluded.document_type,
        chunk_index = excluded.chunk_index,
        total_chunks = excluded.total_chunks,
        content = excluded.content,
        metadata = excluded.metadata,
        embedding = excluded.embedding,
        embedding_model = excluded.embedding_model;
    """

    with _get_connection(db_path) as connection:
        connection.executemany(
            sql,
            records,
        )

    return len(records)


# =========================================================
# RETRIEVAL OPERATIONS
# =========================================================

def load_chunks(
    db_path: str | Path | None = None,
    document_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Load stored chunks and embeddings from SQLite.

    Args:
        db_path: SQLite database path.
        document_id: Optional document ID filter.

    Returns:
        Chunk dictionaries compatible with local_search().
    """

    if document_id is not None and (
        not isinstance(document_id, str)
        or not document_id.strip()
    ):
        raise ValueError(
            "document_id must be a non-empty string."
        )

    initialize_vector_store(db_path)

    sql = """
    SELECT
        chunk_id,
        document_id,
        source,
        document_type,
        chunk_index,
        total_chunks,
        content,
        metadata,
        embedding,
        embedding_model
    FROM knowledge_chunks
    """

    parameters = ()

    if document_id is not None:
        sql += " WHERE document_id = ?"
        parameters = (document_id,)

    sql += " ORDER BY document_id, chunk_index"

    with _get_connection(db_path) as connection:
        rows = connection.execute(
            sql,
            parameters,
        ).fetchall()

    chunks = []

    for row in rows:
        chunks.append({
            "chunk_id": row[0],
            "document_id": row[1],
            "source": row[2],
            "document_type": row[3],
            "chunk_index": row[4],
            "total_chunks": row[5],
            "content": row[6],
            "metadata": json.loads(row[7]),
            "embedding": json.loads(row[8]),
            "embedding_model": row[9],
        })

    return chunks


# =========================================================
# DELETE OPERATIONS
# =========================================================

def delete_document(
    document_id: str,
    db_path: str | Path | None = None,
) -> int:
    """
    Delete all chunks belonging to a document.

    Returns:
        Number of deleted chunks.
    """

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError(
            "document_id must be a non-empty string."
        )

    initialize_vector_store(db_path)

    with _get_connection(db_path) as connection:
        cursor = connection.execute(
            """
            DELETE FROM knowledge_chunks
            WHERE document_id = ?
            """,
            (document_id,),
        )

        return cursor.rowcount


# =========================================================
# STORE STATISTICS
# =========================================================

def count_chunks(
    db_path: str | Path | None = None,
) -> int:
    """
    Return the total number of stored chunks.
    """

    initialize_vector_store(db_path)

    with _get_connection(db_path) as connection:
        result = connection.execute(
            "SELECT COUNT(*) FROM knowledge_chunks"
        ).fetchone()

    return result[0]


def list_document_summaries(
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return indexed document metadata without exposing chunk content."""
    initialize_vector_store(db_path)

    with _get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT
                document_id,
                source,
                document_type,
                COUNT(*) AS chunk_count,
                MAX(total_chunks) AS expected_chunks
            FROM knowledge_chunks
            GROUP BY document_id, source, document_type
            ORDER BY source, document_id
            """
        ).fetchall()

    return [
        {
            "document_id": row[0],
            "source": row[1],
            "document_type": row[2],
            "chunk_count": row[3],
            "expected_chunks": row[4],
        }
        for row in rows
    ]
