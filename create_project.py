from pathlib import Path

PROJECT_NAME = "pipelineguard"

files = [

    # GitHub Actions
    ".github/workflows/ci.yml",
    ".github/workflows/deploy-dev.yml",
    ".github/workflows/deploy-prod.yml",

    # Configuration
    "config/local.yaml",
    "config/limited.yaml",
    "config/azure-dev.yaml",
    "config/azure-prod.yaml",

    # Common
    "src/pipelineguard/__init__.py",
    "src/pipelineguard/common/__init__.py",
    "src/pipelineguard/common/config.py",
    "src/pipelineguard/common/logging.py",
    "src/pipelineguard/common/exceptions.py",

    # Ingestion
    "src/pipelineguard/ingestion/__init__.py",
    "src/pipelineguard/ingestion/jobs_api.py",
    "src/pipelineguard/ingestion/system_tables.py",
    "src/pipelineguard/ingestion/pipeline_events.py",
    "src/pipelineguard/ingestion/billing.py",
    "src/pipelineguard/ingestion/sample_source.py",

    # Lakehouse
    "src/pipelineguard/lakehouse/__init__.py",
    "src/pipelineguard/lakehouse/bronze.py",
    "src/pipelineguard/lakehouse/silver.py",
    "src/pipelineguard/lakehouse/gold.py",
    "src/pipelineguard/lakehouse/schemas.py",

    # Detection
    "src/pipelineguard/detection/__init__.py",
    "src/pipelineguard/detection/failures.py",
    "src/pipelineguard/detection/slow_runs.py",
    "src/pipelineguard/detection/cost_spikes.py",
    "src/pipelineguard/detection/incident_manager.py",

    # Retrieval
    "src/pipelineguard/retrieval/__init__.py",
    "src/pipelineguard/retrieval/document_loader.py",
    "src/pipelineguard/retrieval/chunking.py",
    "src/pipelineguard/retrieval/embeddings.py",
    "src/pipelineguard/retrieval/local_search.py",
    "src/pipelineguard/retrieval/databricks_search.py",

    # Agent
    "src/pipelineguard/agent/__init__.py",
    "src/pipelineguard/agent/prompts.py",
    "src/pipelineguard/agent/tools.py",
    "src/pipelineguard/agent/investigator.py",
    "src/pipelineguard/agent/response_schema.py",
    "src/pipelineguard/agent/guardrails.py",

    # MCP
    "src/pipelineguard/mcp/__init__.py",
    "src/pipelineguard/mcp/server.py",
    "src/pipelineguard/mcp/authentication.py",
    "src/pipelineguard/mcp/authorization.py",

    # Evaluation
    "src/pipelineguard/evaluation/__init__.py",
    "src/pipelineguard/evaluation/evaluate.py",
    "src/pipelineguard/evaluation/metrics.py",
    "src/pipelineguard/evaluation/tracing.py",

    # Entrypoints
    "src/pipelineguard/entrypoints/__init__.py",
    "src/pipelineguard/entrypoints/ingest_main.py",
    "src/pipelineguard/entrypoints/silver_main.py",
    "src/pipelineguard/entrypoints/gold_main.py",
    "src/pipelineguard/entrypoints/detection_main.py",
    "src/pipelineguard/entrypoints/evaluate_main.py",

    # Databricks Resources
    "resources/ingestion_job.yml",
    "resources/transformation_job.yml",
    "resources/detection_job.yml",
    "resources/evaluation_job.yml",

    # Runbooks
    "runbooks/storage_errors.md",
    "runbooks/schema_errors.md",
    "runbooks/permission_errors.md",
    "runbooks/performance_errors.md",
    "runbooks/historical_incidents.md",

    # Sample Data
    "data/sample/job_runs.json",
    "data/sample/pipeline_events.json",
    "data/sample/billing_usage.json",
    "data/sample/incidents.json",

    # Tests
    "tests/conftest.py",
    "tests/unit/.gitkeep",
    "tests/integration/.gitkeep",
    "tests/evaluation/.gitkeep",

    # Documentation
    "docs/architecture.md",
    "docs/setup.md",
    "docs/security.md",
    "docs/deployment.md",
    "docs/operations.md",
    "docs/troubleshooting.md",

    # Scripts
    "scripts/validate_environment.py",
    "scripts/setup_local.py",

    # Root Files
    "databricks.yml",
    "pyproject.toml",
    ".env.example",
    ".gitignore",
    "LICENSE",
    "README.md",
]

project_root = Path(PROJECT_NAME)

for file in files:

    file_path = project_root / file

    # Create parent directories
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Create file if it doesn't already exist
    if not file_path.exists():
        file_path.touch()

    print(f"Created: {file_path}")

print("\nPipelineGuard project structure created successfully!")