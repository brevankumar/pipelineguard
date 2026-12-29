
from unittest.mock import Mock, patch

from pipelineguard.retrieval.knowledge_ingestion import (
    ingest_knowledge_base,
)


def _sample_document():
    """Return a document matching the canonical RAG schema."""

    return {
        "document_id": "doc1",
        "source": "docs/test.md",
        "document_type": "markdown",
        "filename": "test.md",
        "content": "Example document content",
        "metadata": {
            "source": "docs/test.md",
            "document_type": "markdown",
        },
    }


@patch("pipelineguard.retrieval.knowledge_ingestion.upsert_chunks")
@patch("pipelineguard.retrieval.knowledge_ingestion.embed_chunks")
@patch("pipelineguard.retrieval.knowledge_ingestion.chunk_documents")
@patch("pipelineguard.retrieval.knowledge_ingestion.load_knowledge_documents")
def test_ingest_knowledge_base_success(
    mock_load,
    mock_chunk,
    mock_embed,
    mock_upsert,
):
    documents = [_sample_document()]

    chunks = [
        {
            "chunk_id": "doc1::chunk::0",
            "document_id": "doc1",
            "source": "docs/test.md",
            "document_type": "markdown",
            "content": "Example document content",
            "metadata": {},
        }
    ]

    embedded_chunks = [
        {
            **chunks[0],
            "embedding": [0.1, 0.2],
        }
    ]

    mock_load.return_value = documents
    mock_chunk.return_value = chunks
    mock_embed.return_value = embedded_chunks
    mock_upsert.return_value = None

    result = ingest_knowledge_base(
        runbooks_dir="runbooks",
        docs_dir="docs",
        incident_file="incidents.json",
        index=Mock(),
        embedding_client=Mock(),
    )

    assert result == {
        "documents_loaded": 1,
        "chunks_created": 1,
        "chunks_embedded": 1,
        "chunks_upserted": 1,
    }

    mock_load.assert_called_once()
    mock_chunk.assert_called_once()
    mock_embed.assert_called_once()
    mock_upsert.assert_called_once()


@patch("pipelineguard.retrieval.knowledge_ingestion.load_knowledge_documents")
def test_ingestion_with_no_documents(mock_load):
    mock_load.return_value = []

    result = ingest_knowledge_base(
        runbooks_dir="runbooks",
        docs_dir="docs",
        incident_file="incidents.json",
        index=Mock(),
    )

    assert result == {
        "documents_loaded": 0,
        "chunks_created": 0,
        "chunks_embedded": 0,
        "chunks_upserted": 0,
    }


@patch("pipelineguard.retrieval.knowledge_ingestion.chunk_documents")
@patch("pipelineguard.retrieval.knowledge_ingestion.load_knowledge_documents")
def test_ingestion_with_no_chunks(mock_load, mock_chunk):
    mock_load.return_value = [_sample_document()]
    mock_chunk.return_value = []

    result = ingest_knowledge_base(
        runbooks_dir="runbooks",
        docs_dir="docs",
        incident_file="incidents.json",
        index=Mock(),
    )

    assert result == {
        "documents_loaded": 1,
        "chunks_created": 0,
        "chunks_embedded": 0,
        "chunks_upserted": 0,
    }

    mock_chunk.assert_called_once()


@patch("pipelineguard.retrieval.knowledge_ingestion.embed_chunks")
@patch("pipelineguard.retrieval.knowledge_ingestion.chunk_documents")
@patch("pipelineguard.retrieval.knowledge_ingestion.load_knowledge_documents")
def test_ingestion_with_no_embeddings(
    mock_load,
    mock_chunk,
    mock_embed,
):
    mock_load.return_value = [_sample_document()]

    mock_chunk.return_value = [
        {
            "chunk_id": "doc1::chunk::0",
            "document_id": "doc1",
            "source": "docs/test.md",
            "document_type": "markdown",
            "content": "Example document content",
            "metadata": {},
        }
    ]

    mock_embed.return_value = []

    result = ingest_knowledge_base(
        runbooks_dir="runbooks",
        docs_dir="docs",
        incident_file="incidents.json",
        index=Mock(),
    )

    assert result == {
        "documents_loaded": 1,
        "chunks_created": 1,
        "chunks_embedded": 0,
        "chunks_upserted": 0,
    }

    mock_embed.assert_called_once()
