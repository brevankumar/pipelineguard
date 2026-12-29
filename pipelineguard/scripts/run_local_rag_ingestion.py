from pathlib import Path

from pipelineguard.retrieval.knowledge_ingestion import (
    ingest_knowledge_base,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

result = ingest_knowledge_base(
    runbooks_dir=str(PROJECT_ROOT / "runbooks"),
    docs_dir=str(PROJECT_ROOT / "docs"),
    incident_file=None,
    additional_files=[
        str(PROJECT_ROOT / "README.md")
    ],
    provider="ollama",
    ollama_embedding_model="nomic-embed-text",
    vector_db_path=str(
        PROJECT_ROOT / "resources" / "pipelineguard_vectors.db"
    ),
    chunk_size=1000,
    chunk_overlap=150,
)

print("\nPIPELINEGUARD LOCAL RAG INGESTION")
print("---------------------------------")
print(f"Documents loaded : {result['documents_loaded']}")
print(f"Chunks created   : {result['chunks_created']}")
print(f"Chunks embedded  : {result['chunks_embedded']}")
print(f"Chunks stored    : {result['chunks_upserted']}")
