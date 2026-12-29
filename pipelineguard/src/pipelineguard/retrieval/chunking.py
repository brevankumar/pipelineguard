
from typing import Any


def _split_text(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """
    Split text into chunks using character-based sizing.

    Attempts to split at paragraph or word boundaries.
    """

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        if end < text_length:
            # Prefer splitting at a paragraph boundary.
            boundary = text.rfind("\n\n", start, end)

            # Otherwise try a line boundary.
            if boundary == -1:
                boundary = text.rfind("\n", start, end)

            # Otherwise try a word boundary.
            if boundary == -1:
                boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = end - chunk_overlap

        # Prevent infinite loops when splitting short sections.
        if next_start <= start:
            next_start = end

        start = next_start

    return chunks


def chunk_documents(
    documents: list[dict[str, Any]],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[dict[str, Any]]:
    """
    Split loaded documents into smaller chunks.

    Preserves document metadata and adds chunk information.

    Args:
        documents: List of normalized documents.
        chunk_size: Maximum approximate characters per chunk.
        chunk_overlap: Number of overlapping characters.

    Returns:
        List of chunk dictionaries with preserved metadata.
    """

    # Validate input collection.
    if not isinstance(documents, list):
        raise ValueError("documents must be a list.")

    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise ValueError("chunk_size must be an integer.")

    if not isinstance(chunk_overlap, int) or isinstance(chunk_overlap, bool):
        raise ValueError("chunk_overlap must be an integer.")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size."
        )

    chunked_documents = []

    for document in documents:

        # Validate each document.
        if not isinstance(document, dict):
            raise ValueError("Each document must be a dictionary.")

        required_fields = [
            "document_id",
            "source",
            "document_type",
            "content",
        ]

        for field in required_fields:
            if field not in document:
                raise ValueError(
                    f"Document is missing required field: {field}"
                )

        if not isinstance(document["content"], str):
            raise ValueError("Document content must be a string.")

        # Split document content into smaller chunks.
        text_chunks = _split_text(
            text=document["content"],
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        total_chunks = len(text_chunks)

        for index, content in enumerate(text_chunks):

            chunked_documents.append({
                "chunk_id": (
                    f"{document['document_id']}::chunk::{index}"
                ),
                "document_id": document["document_id"],
                "source": document["source"],
                "document_type": document["document_type"],
                "chunk_index": index,
                "total_chunks": total_chunks,
                "content": content,
                "metadata": {
                    **document.get("metadata", {}),
                    "document_id": document["document_id"],
                    "source": document["source"],
                    "document_type": document["document_type"],
                    "chunk_index": index,
                    "total_chunks": total_chunks,
                },
            })

    return chunked_documents
