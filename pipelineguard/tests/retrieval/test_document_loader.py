from pipelineguard.retrieval.document_loader import (
    load_markdown_documents,
)


def test_load_markdown_documents(tmp_path):
    # Create a temporary Markdown file
    docs_dir = tmp_path / "runbooks"
    docs_dir.mkdir()

    file_path = docs_dir / "storage.md"
    file_path.write_text(
        "# Storage Runbook\n\nStorage information.",
        encoding="utf-8",
    )

    # Execute the function
    documents = load_markdown_documents(
        directory=str(docs_dir),
        document_type="runbook",
    )

    # Validate the result
    assert len(documents) == 1
    assert documents[0]["document_id"] == "storage"
    assert documents[0]["document_type"] == "runbook"
    assert "Storage information" in documents[0]["content"]