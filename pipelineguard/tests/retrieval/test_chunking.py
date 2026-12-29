
import pytest

from pipelineguard.retrieval.chunking import chunk_documents


def test_chunk_documents():
    documents = [
        {
            "document_id": "storage",
            "source": "runbooks/storage.md",
            "document_type": "runbook",
            "content": "A " * 100,
            "metadata": {
                "filename": "storage.md"
            },
        }
    ]

    chunks = chunk_documents(
        documents,
        chunk_size=50,
        chunk_overlap=10,
    )

    assert len(chunks) > 1
    assert chunks[0]["document_id"] == "storage"
    assert chunks[0]["chunk_index"] == 0
    assert chunks[0]["total_chunks"] == len(chunks)
    assert all(chunk["content"] for chunk in chunks)


def test_empty_document():
    documents = [
        {
            "document_id": "empty",
            "source": "empty.md",
            "document_type": "runbook",
            "content": "",
        }
    ]

    chunks = chunk_documents(documents)

    assert chunks == []


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        chunk_documents([], chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_documents(
            [],
            chunk_size=100,
            chunk_overlap=100,
        )
