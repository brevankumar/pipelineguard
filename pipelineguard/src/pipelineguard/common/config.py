
import os

from dotenv import load_dotenv

# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()


def _get_env(key: str, default: str = "") -> str:
    """Read and normalize an environment variable."""

    return os.getenv(key, default).strip()


def _get_int(key: str, default: int) -> int:
    """Read an integer environment variable."""

    try:
        return int(_get_env(key, str(default)))
    except ValueError as exc:
        raise ValueError(
            f"Environment variable {key} must be an integer."
        ) from exc


def _get_float(key: str, default: float) -> float:
    """Read a float environment variable."""

    try:
        return float(_get_env(key, str(default)))
    except ValueError as exc:
        raise ValueError(
            f"Environment variable {key} must be a number."
        ) from exc


# =========================================================
# LLM CONFIGURATION
# =========================================================

LLM_PROVIDER = _get_env(
    "LLM_PROVIDER",
    "ollama",
).lower()

OLLAMA_HOST = _get_env(
    "OLLAMA_HOST",
    "http://localhost:11434",
)

OLLAMA_MODEL = _get_env(
    "OLLAMA_MODEL",
    "qwen2.5:0.5b",
)

DATABRICKS_LLM_ENDPOINT = _get_env(
    "DATABRICKS_LLM_ENDPOINT",
)


# =========================================================
# EMBEDDING CONFIGURATION
# =========================================================

EMBEDDING_PROVIDER = _get_env(
    "EMBEDDING_PROVIDER",
    "ollama",
).lower()

OLLAMA_EMBEDDING_MODEL = _get_env(
    "OLLAMA_EMBEDDING_MODEL",
    "nomic-embed-text",
)

DATABRICKS_EMBEDDING_ENDPOINT = _get_env(
    "DATABRICKS_EMBEDDING_ENDPOINT",
    "system.ai.gte-large-en",
)


# =========================================================
# DATABRICKS CONNECTION
# =========================================================

DATABRICKS_TOKEN = os.getenv("DATABRICKS_TOKEN")

DATABRICKS_BASE_URL = os.getenv("DATABRICKS_BASE_URL")

DATABRICKS_CLIENT_ID = _get_env("DATABRICKS_CLIENT_ID")

DATABRICKS_CLIENT_SECRET = os.getenv("DATABRICKS_CLIENT_SECRET")

DATABRICKS_WAREHOUSE_ID = _get_env("DATABRICKS_WAREHOUSE_ID")

DATABRICKS_AI_SEARCH_ENDPOINT = _get_env(
    "DATABRICKS_AI_SEARCH_ENDPOINT",
)

DATABRICKS_AI_SEARCH_INDEX = _get_env(
    "DATABRICKS_AI_SEARCH_INDEX",
)

MCP_ALLOWED_HOSTS = tuple(
    host.strip()
    for host in _get_env(
        "MCP_ALLOWED_HOSTS",
        "localhost:*,127.0.0.1:*",
    ).split(",")
    if host.strip()
)

MCP_ALLOWED_ORIGINS = tuple(
    origin.strip()
    for origin in _get_env("MCP_ALLOWED_ORIGINS").split(",")
    if origin.strip()
)


# =========================================================
# RETRIEVAL CONFIGURATION
# =========================================================

RETRIEVAL_PROVIDER = _get_env(
    "RETRIEVAL_PROVIDER",
    "ollama",
).lower()

RETRIEVAL_TOP_K = _get_int(
    "RETRIEVAL_TOP_K",
    5,
)

CHUNK_SIZE = _get_int(
    "CHUNK_SIZE",
    1000,
)

CHUNK_OVERLAP = _get_int(
    "CHUNK_OVERLAP",
    150,
)


# =========================================================
# LOCAL VECTOR STORE
# =========================================================

VECTOR_DB_PATH = _get_env(
    "PIPELINEGUARD_VECTOR_DB",
    "resources/pipelineguard_vectors.db",
)


# =========================================================
# MODEL GENERATION
# =========================================================

LLM_TEMPERATURE = _get_float(
    "LLM_TEMPERATURE",
    0.1,
)

LLM_MAX_TOKENS = _get_int(
    "LLM_MAX_TOKENS",
    1024,
)


# =========================================================
# CONFIGURATION VALIDATION
# =========================================================

SUPPORTED_LLM_PROVIDERS = {
    "ollama",
    "databricks",
}

SUPPORTED_EMBEDDING_PROVIDERS = {
    "ollama",
    "databricks",
}

SUPPORTED_RETRIEVAL_PROVIDERS = {
    "ollama",
    "databricks",
}


def validate_config() -> None:
    """Validate PipelineGuard configuration."""

    if LLM_PROVIDER not in SUPPORTED_LLM_PROVIDERS:
        raise ValueError(
            f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}"
        )

    if EMBEDDING_PROVIDER not in SUPPORTED_EMBEDDING_PROVIDERS:
        raise ValueError(
            f"Unsupported EMBEDDING_PROVIDER: {EMBEDDING_PROVIDER}"
        )

    if RETRIEVAL_PROVIDER not in SUPPORTED_RETRIEVAL_PROVIDERS:
        raise ValueError(
            f"Unsupported RETRIEVAL_PROVIDER: {RETRIEVAL_PROVIDER}"
        )

    if RETRIEVAL_TOP_K <= 0:
        raise ValueError("RETRIEVAL_TOP_K must be greater than zero.")

    if CHUNK_SIZE <= 0:
        raise ValueError("CHUNK_SIZE must be greater than zero.")

    if CHUNK_OVERLAP < 0 or CHUNK_OVERLAP >= CHUNK_SIZE:
        raise ValueError(
            "CHUNK_OVERLAP must be non-negative and smaller than CHUNK_SIZE."
        )

    if LLM_MAX_TOKENS <= 0:
        raise ValueError("LLM_MAX_TOKENS must be greater than zero.")

    if not 0 <= LLM_TEMPERATURE <= 2:
        raise ValueError(
            "LLM_TEMPERATURE must be between 0 and 2."
        )
