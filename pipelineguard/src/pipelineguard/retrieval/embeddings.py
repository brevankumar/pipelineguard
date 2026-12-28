
import os
from typing import Any


# Databricks embedding configuration.
DEFAULT_EMBEDDING_ENDPOINT = "system.ai.gte-large-en"

# Local Ollama embedding configuration.
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_EMBEDDING_MODEL = "nomic-embed-text"


def _validate_texts(texts: list[str]) -> None:
    """Validate a collection of input texts."""

    if not isinstance(texts, list):
        raise ValueError("Texts must be provided as a list.")

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Every input must be a non-empty string.")


def _validate_embeddings(
    embeddings: Any,
    expected_count: int,
) -> list[list[float]]:
    """Validate and normalize embedding vectors."""

    if not isinstance(embeddings, (list, tuple)):
        raise ValueError("Embeddings must be a list.")

    if len(embeddings) != expected_count:
        raise ValueError(
            "Embedding count does not match input text count."
        )

    validated_embeddings = []

    for index, vector in enumerate(embeddings):
        if not isinstance(vector, (list, tuple)) or not vector:
            raise ValueError(
                f"Invalid embedding vector at index {index}."
            )

        if any(
            not isinstance(value, (int, float)) or isinstance(value, bool)
            for value in vector
        ):
            raise ValueError(
                f"Embedding at index {index} contains non-numeric values."
            )

        validated_embeddings.append(
            [float(value) for value in vector]
        )

    return validated_embeddings


# ---------------------------------------------------------
# DATABRICKS EMBEDDINGS
# ---------------------------------------------------------

def _create_databricks_client() -> Any:
    """
    Create a Databricks WorkspaceClient.

    Import is delayed so local tests can run without
    requiring the Databricks SDK when a mock client is supplied.
    """

    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise ImportError(
            "Install the Databricks SDK: "
            "pip install databricks-sdk"
        ) from exc

    return WorkspaceClient()


def _extract_databricks_embeddings(
    response: Any,
) -> list[list[float]]:
    """
    Extract embedding vectors from a Databricks response.

    Supports Foundation Model API and prediction-style responses.
    """

    data = (
        response.get("data")
        if isinstance(response, dict)
        else getattr(response, "data", None)
    )

    if data is not None:
        vectors = []

        for item in data:
            if isinstance(item, dict):
                vector = item.get("embedding")
            else:
                vector = getattr(item, "embedding", None)

            if vector is None:
                raise ValueError(
                    "Embedding response is missing an embedding vector."
                )

            vectors.append(vector)

        return vectors

    predictions = (
        response.get("predictions")
        if isinstance(response, dict)
        else getattr(response, "predictions", None)
    )

    if predictions is not None:
        return predictions

    raise ValueError(
        "Could not find embeddings in the Databricks response."
    )


def embed_texts(
    texts: list[str],
    endpoint_name: str = DEFAULT_EMBEDDING_ENDPOINT,
    client: Any = None,
) -> list[list[float]]:
    """
    Generate embeddings using a Databricks serving endpoint.
    """

    _validate_texts(texts)

    if not texts:
        return []

    if not isinstance(endpoint_name, str) or not endpoint_name.strip():
        raise ValueError("Endpoint name must be a non-empty string.")

    if client is None:
        client = _create_databricks_client()

    response = client.serving_endpoints.query(
        name=endpoint_name,
        input=texts,
    )

    embeddings = _extract_databricks_embeddings(response)

    return _validate_embeddings(embeddings, len(texts))


def embed_query(
    query: str,
    endpoint_name: str = DEFAULT_EMBEDDING_ENDPOINT,
    client: Any = None,
) -> list[float]:
    """
    Generate a query embedding using Databricks.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must be a non-empty string.")

    embeddings = embed_texts(
        texts=[query],
        endpoint_name=endpoint_name,
        client=client,
    )

    return embeddings[0]


def embed_chunks(
    chunks: list[dict[str, Any]],
    endpoint_name: str = DEFAULT_EMBEDDING_ENDPOINT,
    client: Any = None,
) -> list[dict[str, Any]]:
    """
    Generate Databricks embeddings for document chunks.

    Preserves existing chunk fields and adds an embedding field.
    """

    if not chunks:
        return []

    texts = []

    for index, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            raise ValueError(f"Chunk at index {index} must be a dictionary.")

        content = chunk.get("content")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Chunk at index {index} has empty or invalid content."
            )

        texts.append(content)

    embeddings = embed_texts(
        texts=texts,
        endpoint_name=endpoint_name,
        client=client,
    )

    return [
        {**chunk, "embedding": embedding}
        for chunk, embedding in zip(chunks, embeddings)
    ]


# ---------------------------------------------------------
# OLLAMA LOCAL EMBEDDINGS
# ---------------------------------------------------------

def _create_ollama_client(host: str) -> Any:
    """
    Create a native Ollama Python client.

    Import is delayed so Databricks-only functionality
    does not require the Ollama package.
    """

    try:
        import ollama
    except ImportError as exc:
        raise ImportError(
            "Install the Ollama Python package using: "
            "pip install ollama"
        ) from exc

    return ollama.Client(host=host)


def _extract_ollama_embeddings(response: Any) -> list[list[float]]:
    """
    Extract embedding vectors from a native Ollama response.

    Ollama Client.embed() returns an embeddings field.
    """

    embeddings = (
        response.get("embeddings")
        if isinstance(response, dict)
        else getattr(response, "embeddings", None)
    )

    if embeddings is None:
        raise ValueError(
            "Could not find embeddings in the Ollama response."
        )

    return embeddings


def embed_texts_ollama(
    texts: list[str],
    model_name: str | None = None,
    host: str | None = None,
    client: Any = None,
) -> list[list[float]]:
    """
    Generate embeddings using a local Ollama embedding model.

    Args:
        texts: Text strings to embed.
        model_name: Ollama embedding model name.
        host: Ollama server URL.
        client: Optional Ollama client, useful for testing.

    Returns:
        One numerical embedding vector per input string.
    """

    _validate_texts(texts)

    if not texts:
        return []

    model_name = (
        model_name
        or os.getenv(
            "OLLAMA_EMBEDDING_MODEL",
            DEFAULT_OLLAMA_EMBEDDING_MODEL,
        )
    )

    host = (
        host
        or os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST)
    )

    if not isinstance(model_name, str) or not model_name.strip():
        raise ValueError("Ollama embedding model name must be non-empty.")

    if not isinstance(host, str) or not host.strip():
        raise ValueError("Ollama host must be non-empty.")

    if client is None:
        client = _create_ollama_client(host)

    response = client.embed(
        model=model_name,
        input=texts,
    )

    embeddings = _extract_ollama_embeddings(response)

    return _validate_embeddings(embeddings, len(texts))


def embed_query_ollama(
    query: str,
    model_name: str | None = None,
    host: str | None = None,
    client: Any = None,
) -> list[float]:
    """
    Generate a search query embedding using local Ollama.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must be a non-empty string.")

    embeddings = embed_texts_ollama(
        texts=[query],
        model_name=model_name,
        host=host,
        client=client,
    )

    return embeddings[0]


def embed_chunks_ollama(
    chunks: list[dict[str, Any]],
    model_name: str | None = None,
    host: str | None = None,
    client: Any = None,
) -> list[dict[str, Any]]:
    """
    Generate Ollama embeddings for document chunks.

    Preserves existing chunk fields and adds an embedding field.
    """

    if not chunks:
        return []

    texts = []

    for index, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            raise ValueError(f"Chunk at index {index} must be a dictionary.")

        content = chunk.get("content")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Chunk at index {index} has empty or invalid content."
            )

        texts.append(content)

    embeddings = embed_texts_ollama(
        texts=texts,
        model_name=model_name,
        host=host,
        client=client,
    )

    return [
        {**chunk, "embedding": embedding}
        for chunk, embedding in zip(chunks, embeddings)
    ]
