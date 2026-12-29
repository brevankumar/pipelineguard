
from typing import Any

from pipelineguard.common.config import (
    DATABRICKS_BASE_URL,
    DATABRICKS_CLIENT_ID,
    DATABRICKS_CLIENT_SECRET,
    DATABRICKS_TOKEN,
)

DEFAULT_RESULT_COUNT = 5

SEARCH_COLUMNS = [
    "id",
    "document_id",
    "source",
    "document_type",
    "chunk_index",
    "total_chunks",
    "content",
]


def create_search_client() -> Any:
    """
    Create a Databricks AI Search client.

    Databricks notebook authentication is automatically detected.
    """
    try:
        from databricks.ai_search.client import AISearchClient
    except ImportError as exc:
        raise ImportError(
            "Install the Databricks AI Search SDK: "
            "pip install databricks-ai-search"
        ) from exc

    if bool(DATABRICKS_CLIENT_ID) != bool(DATABRICKS_CLIENT_SECRET):
        raise ValueError(
            "DATABRICKS_CLIENT_ID and DATABRICKS_CLIENT_SECRET must be "
            "configured together."
        )

    if DATABRICKS_CLIENT_ID:
        if not DATABRICKS_BASE_URL:
            raise ValueError(
                "DATABRICKS_BASE_URL is required for service-principal "
                "AI Search authentication."
            )
        return AISearchClient(
            workspace_url=DATABRICKS_BASE_URL,
            service_principal_client_id=DATABRICKS_CLIENT_ID,
            service_principal_client_secret=DATABRICKS_CLIENT_SECRET,
        )

    if DATABRICKS_TOKEN or DATABRICKS_BASE_URL:
        if not DATABRICKS_TOKEN or not DATABRICKS_BASE_URL:
            raise ValueError(
                "DATABRICKS_BASE_URL and DATABRICKS_TOKEN must be "
                "configured together."
            )
        return AISearchClient(
            workspace_url=DATABRICKS_BASE_URL,
            personal_access_token=DATABRICKS_TOKEN,
        )

    return AISearchClient()


def create_direct_access_index(
    client: Any,
    endpoint_name: str,
    index_name: str,
    embedding_dimension: int,
) -> Any:
    """
    Create a Direct Vector Access Index.

    index_name must use the Unity Catalog format:
    catalog.schema.index_name
    """

    if not endpoint_name.strip():
        raise ValueError("endpoint_name cannot be empty.")

    if len(index_name.split(".")) != 3:
        raise ValueError(
            "index_name must be catalog.schema.index_name."
        )

    if embedding_dimension <= 0:
        raise ValueError(
            "embedding_dimension must be greater than zero."
        )

    return client.create_direct_access_index(
        endpoint_name=endpoint_name,
        index_name=index_name,
        primary_key="id",
        embedding_dimension=embedding_dimension,
        embedding_vector_column="embedding",
        schema={
            "id": "string",
            "document_id": "string",
            "source": "string",
            "document_type": "string",
            "chunk_index": "int",
            "total_chunks": "int",
            "content": "string",
            "embedding": "array<float>",
        },
    )


def get_search_index(
    client: Any,
    index_name: str,
    endpoint_name: str | None = None,
) -> Any:
    """
    Retrieve an existing AI Search index.
    """
    if not index_name.strip():
        raise ValueError("index_name cannot be empty.")

    if endpoint_name is not None and not endpoint_name.strip():
        raise ValueError("endpoint_name cannot be empty.")

    arguments = {"index_name": index_name}
    if endpoint_name is not None:
        arguments["endpoint_name"] = endpoint_name

    return client.get_index(**arguments)


def _prepare_index_records(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Convert embedded chunks into the index schema.
    """
    records = []

    for position, chunk in enumerate(chunks):
        required_fields = [
            "chunk_id",
            "document_id",
            "source",
            "document_type",
            "chunk_index",
            "total_chunks",
            "content",
            "embedding",
        ]

        for field in required_fields:
            if field not in chunk:
                raise ValueError(
                    f"Chunk at position {position} "
                    f"is missing field: {field}"
                )

        embedding = chunk["embedding"]

        if not isinstance(embedding, (list, tuple)) or not embedding:
            raise ValueError(
                f"Chunk at position {position} "
                "has an invalid embedding."
            )

        if any(
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            for value in embedding
        ):
            raise ValueError(
                f"Chunk at position {position} "
                "contains non-numeric embedding values."
            )

        if not isinstance(chunk["content"], str) or not chunk["content"].strip():
            raise ValueError(
                f"Chunk at position {position} has empty content."
            )

        records.append({
            "id": str(chunk["chunk_id"]),
            "document_id": str(chunk["document_id"]),
            "source": str(chunk["source"]),
            "document_type": str(chunk["document_type"]),
            "chunk_index": int(chunk["chunk_index"]),
            "total_chunks": int(chunk["total_chunks"]),
            "content": chunk["content"],
            "embedding": [
                float(value) for value in embedding
            ],
        })

    return records


def upsert_chunks(
    index: Any,
    chunks: list[dict[str, Any]],
) -> Any:
    """
    Insert or update embedded chunks in the AI Search index.

    Existing records with the same primary key are updated.
    """
    if not chunks:
        return None

    records = _prepare_index_records(chunks)

    return index.upsert(inputs=records)


def search_chunks(
    index: Any,
    query_embedding: list[float],
    num_results: int = DEFAULT_RESULT_COUNT,
    filters: Any = None,
) -> Any:
    """
    Search the AI Search index using a query embedding.

    Returns the Databricks search response.
    """
    if not query_embedding:
        raise ValueError("query_embedding cannot be empty.")

    if any(
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        for value in query_embedding
    ):
        raise ValueError(
            "query_embedding must contain numeric values."
        )

    if num_results <= 0:
        raise ValueError(
            "num_results must be greater than zero."
        )

    return index.similarity_search(
        query_vector=[
            float(value) for value in query_embedding
        ],
        columns=SEARCH_COLUMNS,
        num_results=num_results,
        filters=filters,
        query_type="ANN",
    )
