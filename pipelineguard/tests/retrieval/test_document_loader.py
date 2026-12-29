
from pathlib import Path

from pipelineguard.retrieval.document_loader import (
    load_knowledge_documents,
)


def test_load_knowledge_documents_includes_source_fields(
    tmp_path: Path,
):
    docs_dir = tmp_path / "docs"
    runbooks_dir = tmp_path / "runbooks"

    docs_dir.mkdir()
    runbooks_dir.mkdir()

    (docs_dir / "architecture.md").write_text(
        "# Architecture\nPipelineGuard architecture.",
        encoding="utf-8",
    )

    (runbooks_dir / "storage.md").write_text(
        "# Storage\nTroubleshoot PATH_NOT_FOUND.",
        encoding="utf-8",
    )

    readme = tmp_path / "README.md"
    readme.write_text(
        "# PipelineGuard\nProject overview.",
        encoding="utf-8",
    )

    documents = load_knowledge_documents(
        runbooks_dir=str(runbooks_dir),
        docs_dir=str(docs_dir),
        additional_files=[str(readme)],
    )

    assert len(documents) == 3

    for document in documents:
        assert document["document_id"]
        assert document["source"]
        assert document["filename"]
        assert document["content"]
        assert document["metadata"]["source"] == document["source"]


def test_load_knowledge_documents_preserves_source_path(
    tmp_path: Path,
):
    docs_dir = tmp_path / "docs"
    runbooks_dir = tmp_path / "runbooks"

    docs_dir.mkdir()
    runbooks_dir.mkdir()

    markdown_file = docs_dir / "setup.md"
    markdown_file.write_text(
        "# Setup instructions",
        encoding="utf-8",
    )

    documents = load_knowledge_documents(
        runbooks_dir=str(runbooks_dir),
        docs_dir=str(docs_dir),
    )

    assert len(documents) == 1
    assert documents[0]["source"] == str(markdown_file.resolve())
    assert documents[0]["filename"] == "setup.md"
