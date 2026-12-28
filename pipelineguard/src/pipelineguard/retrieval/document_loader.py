import json
from pathlib import Path
from typing import Any


def load_markdown_documents(
    directory: str,
    document_type: str,
) -> list[dict[str, Any]]:
    """
    Load Markdown files from a directory.

    Args:
        directory: Directory containing Markdown files.
        document_type: Category such as 'runbook' or 'documentation'.

    Returns:
        A list of normalized document dictionaries.
    """

    directory_path = Path(directory)

    if not directory_path.exists():
        raise FileNotFoundError(
            f"Directory does not exist: {directory}"
        )

    if not directory_path.is_dir():
        raise NotADirectoryError(
            f"Expected a directory: {directory}"
        )

    documents = []

    for file_path in sorted(directory_path.rglob("*.md")):

        content = file_path.read_text(
            encoding="utf-8"
        ).strip()

        if not content:
            continue

        documents.append({
            "document_id": file_path.stem,
            "source": str(file_path),
            "document_type": document_type,
            "content": content,
            "metadata": {
                "filename": file_path.name,
                "document_type": document_type,
            },
        })

    return documents


def _extract_incident_records(
    data: Any,
) -> list[dict[str, Any]]:
    """
    Normalize supported JSON structures into incident records.

    Supports:
        - A JSON array of records.
        - A single JSON object.
        - An object containing an 'incidents' array.

    Does not assume a fixed incident schema.
    """

    if isinstance(data, list):
        records = data

    elif isinstance(data, dict):

        incidents = data.get("incidents")

        if isinstance(incidents, list):
            records = incidents
        else:
            records = [data]

    else:
        raise ValueError(
            "Incident JSON must contain an object or array."
        )

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            raise ValueError(
                f"Incident record at index {index} "
                "must be a JSON object."
            )

    return records


def load_incident_documents(
    file_path: str,
) -> list[dict[str, Any]]:
    """
    Load approved historical incident records from JSON.

    Each incident becomes an individual RAG document.
    """

    incident_path = Path(file_path)

    if not incident_path.exists():
        raise FileNotFoundError(
            f"Incident file does not exist: {file_path}"
        )

    with incident_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        data = json.load(file)

    records = _extract_incident_records(data)

    documents = []

    for index, record in enumerate(records):

        incident_id = (
            record.get("incident_id")
            or record.get("id")
            or f"incident_{index + 1}"
        )

        content = json.dumps(
            record,
            ensure_ascii=False,
            indent=2,
        )

        documents.append({
            "document_id": str(incident_id),
            "source": str(incident_path),
            "document_type": "historical_incident",
            "content": content,
            "metadata": {
                "incident_id": str(incident_id),
                "document_type": "historical_incident",
            },
        })

    return documents


def load_knowledge_documents(
    runbooks_dir: str,
    docs_dir: str,
    incident_file: str,
) -> list[dict[str, Any]]:
    """
    Load all approved PipelineGuard RAG knowledge sources.

    Evaluation datasets are deliberately excluded.
    """

    documents = []

    documents.extend(
        load_markdown_documents(
            directory=runbooks_dir,
            document_type="runbook",
        )
    )

    documents.extend(
        load_markdown_documents(
            directory=docs_dir,
            document_type="documentation",
        )
    )

    documents.extend(
        load_incident_documents(
            file_path=incident_file,
        )
    )

    return documents
