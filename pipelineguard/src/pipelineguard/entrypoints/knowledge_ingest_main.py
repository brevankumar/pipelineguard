"""CLI for ingesting runbooks and documentation into the knowledge index."""

import argparse
import json

from pipelineguard.common.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATABRICKS_AI_SEARCH_ENDPOINT,
    DATABRICKS_AI_SEARCH_INDEX,
    DATABRICKS_EMBEDDING_ENDPOINT,
    OLLAMA_EMBEDDING_MODEL,
    RETRIEVAL_PROVIDER,
    VECTOR_DB_PATH,
)
from pipelineguard.retrieval.databricks_search import (
    create_search_client,
    get_search_index,
)
from pipelineguard.retrieval.knowledge_ingestion import ingest_knowledge_base


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest PipelineGuard runbooks and documentation."
    )
    parser.add_argument("--runbooks-dir", default="runbooks")
    parser.add_argument("--docs-dir", default="docs")
    parser.add_argument("--incident-file")
    parser.add_argument(
        "--additional-file",
        action="append",
        default=[],
        help="Additional approved Markdown source; may be supplied more than once.",
    )
    parser.add_argument(
        "--provider",
        choices=("databricks", "ollama"),
        default=RETRIEVAL_PROVIDER,
    )
    parser.add_argument("--endpoint-name", default=DATABRICKS_AI_SEARCH_ENDPOINT)
    parser.add_argument("--index-name", default=DATABRICKS_AI_SEARCH_INDEX)
    parser.add_argument(
        "--embedding-endpoint",
        default=DATABRICKS_EMBEDDING_ENDPOINT,
    )
    parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=CHUNK_OVERLAP)
    parser.add_argument("--vector-db-path", default=VECTOR_DB_PATH)
    parser.add_argument(
        "--ollama-embedding-model",
        default=OLLAMA_EMBEDDING_MODEL,
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    index = None
    embedding_client = None
    if args.provider == "databricks":
        if not args.endpoint_name or not args.index_name:
            raise ValueError(
                "Databricks ingestion requires --endpoint-name and --index-name "
                "or their environment settings."
            )
        search_client = create_search_client()
        index = get_search_index(
            client=search_client,
            endpoint_name=args.endpoint_name,
            index_name=args.index_name,
        )

    result = ingest_knowledge_base(
        runbooks_dir=args.runbooks_dir,
        docs_dir=args.docs_dir,
        incident_file=args.incident_file,
        additional_files=args.additional_file,
        index=index,
        embedding_endpoint=args.embedding_endpoint,
        embedding_client=embedding_client,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        provider=args.provider,
        vector_db_path=args.vector_db_path,
        ollama_embedding_model=args.ollama_embedding_model,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
