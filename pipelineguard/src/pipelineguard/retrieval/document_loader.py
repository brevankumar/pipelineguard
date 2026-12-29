
import hashlib
import json

from pathlib import Path
from typing import Any


def _create_document_id(source: str, record_index: int | None = None) -> str:
    """Generate a stable, unique document ID."""

    normalized_source = str(Path(source).resolve()).lower()

    if record_index is not None:
        normalized_source = f"{normalized_source}::{record_index}"

    return hashlib.sha256(
        normalized_source.encode("utf-8")
    ).hexdigest()


def _build_document(
    source: Path,
    content: str,
    project_root: Path,
    document_type: str = "markdown",
    record_index: int | None = None,
) -> dict[str, Any]:
    """Build a document using the canonical RAG document schema."""

    resolved_source = str(source.resolve())

    try:
        relative_path = str(
            source.resolve().relative_to(project_root.resolve())
        )
    except ValueError:
        relative_path = resolved_source

    return {
        "document_id": _create_document_id(
            resolved_source,
            record_index,
        ),
        "source": resolved_source,
        "document_type": document_type,
        "filename": source.name,
        "content": content,
        "metadata": {
            "source": resolved_source,
            "document_type": document_type,
            "file_name": source.name,
            "file_extension": source.suffix,
            "relative_path": relative_path,
        },
    }


def _load_markdown_file(
    file_path: Path,
    project_root: Path,
) -> dict[str, Any]:
    """Load one Markdown document."""

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Markdown file not found: {file_path}"
        )

    if file_path.suffix.lower() != ".md":
        raise ValueError(
            f"Unsupported document type: {file_path}"
        )

    content = file_path.read_text(encoding="utf-8")

    if not content.strip():
        raise ValueError(
            f"Markdown document is empty: {file_path}"
        )

    return _build_document(
        source=file_path,
        content=content,
        project_root=project_root,
        document_type="markdown",
    )


def _load_markdown_directory(
    directory: Path,
    project_root: Path,
) -> list[dict[str, Any]]:
    """Recursively load Markdown documents."""

    if not directory.exists():
        raise FileNotFoundError(
            f"Directory not found: {directory}"
        )

    if not directory.is_dir():
        raise NotADirectoryError(
            f"Expected a directory: {directory}"
        )

    documents = []

    for file_path in sorted(directory.rglob("*")):
        if file_path.is_file() and file_path.suffix.lower() == ".md":
            documents.append(
                _load_markdown_file(
                    file_path=file_path,
                    project_root=project_root,
                )
            )

    return documents


def _load_incident_json(
    incident_file: str | None,
    project_root: Path,
) -> list[dict[str, Any]]:
    """Load optional incident JSON records."""

    if incident_file is None:
        return []

    file_path = Path(incident_file).resolve()

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Incident file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if isinstance(records, dict):
        records = [records]

    if not isinstance(records, list):
        raise ValueError(
            "Incident JSON must contain an object or a list of objects."
        )

    documents = []

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(
                f"Incident record at index {index} must be an object."
            )

        content = json.dumps(
            record,
            ensure_ascii=False,
            indent=2,
        )

        documents.append(
            _build_document(
                source=file_path,
                content=content,
                project_root=project_root,
                document_type="incident_json",
                record_index=index,
            )
        )

    return documents


def load_knowledge_documents(
    runbooks_dir: str,
    docs_dir: str,
    incident_file: str | None = None,
    additional_files: list[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Load Markdown documentation, runbooks, optional README files,
    and optional incident JSON records.

    Canonical document schema:
        document_id
        source
        document_type
        filename
        content
        metadata
    """

    runbooks_path = Path(runbooks_dir).resolve()
    docs_path = Path(docs_dir).resolve()

    if not runbooks_path.is_dir():
        raise NotADirectoryError(
            f"Runbooks directory not found: {runbooks_path}"
        )

    if not docs_path.is_dir():
        raise NotADirectoryError(
            f"Documentation directory not found: {docs_path}"
        )

    # Determine the common project root.
    import os

    project_root = Path(
        os.path.commonpath(
            [str(runbooks_path), str(docs_path)]
        )
    ).resolve()

    documents = []

    # Load runbooks.
    documents.extend(
        _load_markdown_directory(
            directory=runbooks_path,
            project_root=project_root,
        )
    )

    # Load documentation.
    documents.extend(
        _load_markdown_directory(
            directory=docs_path,
            project_root=project_root,
        )
    )

    # Load additional Markdown files, such as README.md.
    for additional_file in additional_files or []:
        file_path = Path(additional_file).resolve()

        if not file_path.is_relative_to(project_root):
            raise ValueError(
                f"Additional file must be inside project root: {file_path}"
            )

        documents.append(
            _load_markdown_file(
                file_path=file_path,
                project_root=project_root,
            )
        )

    # Load optional incident JSON.
    documents.extend(
        _load_incident_json(
            incident_file=incident_file,
            project_root=project_root,
        )
    )

    return documents
