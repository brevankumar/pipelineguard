
import sqlite3

import pytest

from pipelineguard.retrieval.local_vector_store import (
    count_chunks,
    delete_document,
    initialize_vector_store,
    list_document_summaries,
    load_chunks,
    upsert_chunks,
)


@pytest.fixture
def db_path(tmp_path):
    """Provide an isolated SQLite database for each test."""
    return tmp_path / "test_vectors.db"


@pytest.fixture
def sample_chunks():
    """Provide sample knowledge chunks."""
    return [
        {
            "chunk_id": "storage_0",
            "document_id": "storage_errors",
            "source": "storage_errors.md",
            "document_type": "runbook",
            "chunk_index": 0,
            "total_chunks": 2,
            "content": "Check whether the storage path exists.",
            "metadata": {"category": "storage"},
            "embedding": [0.1, 0.2, 0.3],
        },
        {
            "chunk_id": "storage_1",
            "document_id": "storage_errors",
            "source": "storage_errors.md",
            "document_type": "runbook",
            "chunk_index": 1,
            "total_chunks": 2,
            "content": "Verify storage access permissions.",
            "metadata": {"category": "permissions"},
            "embedding": [0.4, 0.5, 0.6],
        },
        {
            "chunk_id": "permission_0",
            "document_id": "permission_errors",
            "source": "permission_errors.md",
            "document_type": "runbook",
            "chunk_index": 0,
            "total_chunks": 1,
            "content": "Check the identity permissions.",
            "metadata": {"category": "security"},
            "embedding": [0.7, 0.8, 0.9],
        },
    ]


def test_initialize_vector_store_creates_table_and_index(db_path):
    initialize_vector_store(db_path)

    with sqlite3.connect(db_path) as connection:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

        indexes = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'index'
            """
        ).fetchall()

    assert ("knowledge_chunks",) in tables
    assert ("idx_knowledge_chunks_document_id",) in indexes


def test_upsert_chunks_inserts_records(db_path, sample_chunks):
    processed = upsert_chunks(
        sample_chunks,
        embedding_model="nomic-embed-text",
        db_path=db_path,
    )

    assert processed == 3
    assert count_chunks(db_path) == 3


def test_load_chunks_returns_stored_records(db_path, sample_chunks):
    upsert_chunks(
        sample_chunks,
        embedding_model="nomic-embed-text",
        db_path=db_path,
    )

    chunks = load_chunks(db_path)

    assert len(chunks) == 3
    assert chunks[0]["chunk_id"] == "permission_0"
    assert chunks[0]["embedding_model"] == "nomic-embed-text"
    assert isinstance(chunks[0]["embedding"], list)
    assert isinstance(chunks[0]["metadata"], dict)


def test_list_document_summaries_groups_chunks_without_content(
    db_path,
    sample_chunks,
):
    upsert_chunks(sample_chunks, db_path=db_path)

    documents = list_document_summaries(db_path)

    assert documents == [
        {
            "document_id": "permission_errors",
            "source": "permission_errors.md",
            "document_type": "runbook",
            "chunk_count": 1,
            "expected_chunks": 1,
        },
        {
            "document_id": "storage_errors",
            "source": "storage_errors.md",
            "document_type": "runbook",
            "chunk_count": 2,
            "expected_chunks": 2,
        },
    ]


def test_load_chunks_filters_by_document_id(db_path, sample_chunks):
    upsert_chunks(sample_chunks, db_path=db_path)

    chunks = load_chunks(
        db_path=db_path,
        document_id="storage_errors",
    )

    assert len(chunks) == 2
    assert all(
        chunk["document_id"] == "storage_errors"
        for chunk in chunks
    )


def test_upsert_chunks_updates_existing_record(db_path, sample_chunks):
    upsert_chunks(
        [sample_chunks[0]],
        embedding_model="nomic-embed-text",
        db_path=db_path,
    )

    updated_chunk = {
        **sample_chunks[0],
        "content": "Updated storage troubleshooting guidance.",
        "embedding": [0.9, 0.8, 0.7],
    }

    processed = upsert_chunks(
        [updated_chunk],
        embedding_model="nomic-embed-text",
        db_path=db_path,
    )

    chunks = load_chunks(db_path)

    assert processed == 1
    assert count_chunks(db_path) == 1
    assert chunks[0]["content"] == (
        "Updated storage troubleshooting guidance."
    )
    assert chunks[0]["embedding"] == [0.9, 0.8, 0.7]


def test_upsert_chunks_returns_zero_for_empty_list(db_path):
    assert upsert_chunks([], db_path=db_path) == 0
    assert count_chunks(db_path) == 0


def test_delete_document_removes_only_matching_chunks(
    db_path,
    sample_chunks,
):
    upsert_chunks(sample_chunks, db_path=db_path)

    deleted = delete_document(
        "storage_errors",
        db_path=db_path,
    )

    assert deleted == 2
    assert count_chunks(db_path) == 1

    remaining = load_chunks(db_path)

    assert remaining[0]["document_id"] == "permission_errors"


def test_delete_document_returns_zero_for_unknown_document(db_path):
    deleted = delete_document(
        "unknown_document",
        db_path=db_path,
    )

    assert deleted == 0


def test_upsert_chunks_rejects_invalid_input(db_path):
    with pytest.raises(ValueError, match="chunks must be a list"):
        upsert_chunks("invalid", db_path=db_path)


def test_upsert_chunks_rejects_missing_required_field(db_path):
    invalid_chunk = {
        "chunk_id": "invalid_0",
        "document_id": "invalid",
    }

    with pytest.raises(ValueError, match="missing field"):
        upsert_chunks([invalid_chunk], db_path=db_path)


def test_upsert_chunks_rejects_invalid_embedding(db_path, sample_chunks):
    invalid_chunk = {
        **sample_chunks[0],
        "embedding": [0.1, float("nan")],
    }

    with pytest.raises(ValueError, match="invalid embedding values"):
        upsert_chunks([invalid_chunk], db_path=db_path)


def test_upsert_chunks_rejects_invalid_metadata(db_path, sample_chunks):
    invalid_chunk = {
        **sample_chunks[0],
        "metadata": {"invalid": object()},
    }

    with pytest.raises(ValueError, match="not JSON serializable"):
        upsert_chunks([invalid_chunk], db_path=db_path)


def test_upsert_chunks_rejects_invalid_embedding_model(
    db_path,
    sample_chunks,
):
    with pytest.raises(ValueError, match="embedding_model"):
        upsert_chunks(
            sample_chunks,
            embedding_model=" ",
            db_path=db_path,
        )


def test_load_chunks_rejects_empty_document_id(db_path):
    with pytest.raises(ValueError, match="document_id"):
        load_chunks(
            db_path=db_path,
            document_id=" ",
        )


def test_delete_document_rejects_empty_document_id(db_path):
    with pytest.raises(ValueError, match="document_id"):
        delete_document(
            " ",
            db_path=db_path,
        )


def test_in_memory_database_is_rejected():
    with pytest.raises(ValueError, match="In-memory SQLite"):
        initialize_vector_store(":memory:")


def test_metadata_is_serialized_and_restored(db_path, sample_chunks):
    upsert_chunks([sample_chunks[0]], db_path=db_path)

    chunks = load_chunks(db_path)

    assert chunks[0]["metadata"] == {"category": "storage"}


def test_count_chunks_returns_zero_for_empty_database(db_path):
    assert count_chunks(db_path) == 0
