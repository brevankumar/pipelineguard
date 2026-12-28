
import os

from dotenv import load_dotenv


# Load environment variables from the project .env file.
load_dotenv()


# --------------------------------------------------
# LLM Provider Configuration
# --------------------------------------------------

LLM_PROVIDER = os.getenv(
    "LLM_PROVIDER",
    "ollama",
).strip().lower()

OLLAMA_HOST = os.getenv(
    "OLLAMA_HOST",
    "http://localhost:11434",
).strip()

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:0.5b",
).strip()


# --------------------------------------------------
# Embedding Configuration
# --------------------------------------------------

EMBEDDING_PROVIDER = os.getenv(
    "EMBEDDING_PROVIDER",
    "ollama",
).strip().lower()

OLLAMA_EMBEDDING_MODEL = os.getenv(
    "OLLAMA_EMBEDDING_MODEL",
    "nomic-embed-text",
).strip()


# --------------------------------------------------
# Databricks Configuration
# --------------------------------------------------

DATABRICKS_TOKEN = os.getenv(
    "DATABRICKS_TOKEN",
)

DATABRICKS_BASE_URL = os.getenv(
    "DATABRICKS_BASE_URL",
)

DATABRICKS_LLM_ENDPOINT = os.getenv(
    "DATABRICKS_LLM_ENDPOINT",
)

DATABRICKS_EMBEDDING_ENDPOINT = os.getenv(
    "DATABRICKS_EMBEDDING_ENDPOINT",
    "system.ai.gte-large-en",
).strip()


# --------------------------------------------------
# Retrieval Configuration
# --------------------------------------------------

RETRIEVAL_PROVIDER = os.getenv(
    "RETRIEVAL_PROVIDER",
    "ollama",
).strip().lower()

RETRIEVAL_TOP_K = int(
    os.getenv("RETRIEVAL_TOP_K", "5")
)

CHUNK_SIZE = int(
    os.getenv("CHUNK_SIZE", "1000")
)

CHUNK_OVERLAP = int(
    os.getenv("CHUNK_OVERLAP", "150")
)


# --------------------------------------------------
# Local Vector Store Configuration
# --------------------------------------------------

VECTOR_DB_PATH = os.getenv(
    "PIPELINEGUARD_VECTOR_DB",
    "resources/pipelineguard_vectors.db",
).strip()


# --------------------------------------------------
# Model Generation Configuration
# --------------------------------------------------

LLM_TEMPERATURE = float(
    os.getenv("LLM_TEMPERATURE", "0.1")
)

LLM_MAX_TOKENS = int(
    os.getenv("LLM_MAX_TOKENS", "1024")
)
