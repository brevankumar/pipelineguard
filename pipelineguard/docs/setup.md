# PipelineGuard Setup Guide

## 1. Overview

This document describes the prerequisites and setup procedures for PipelineGuard.

PipelineGuard is a modular Python-based data observability and operational monitoring platform built on Databricks.

The setup process covers:

- Development environment preparation.
- Python environment configuration.
- Project dependency installation.
- Databricks workspace configuration.
- Unity Catalog configuration.
- Volume configuration.
- Python wheel packaging.
- Knowledge document preparation.
- Initial validation.

## 2. Prerequisites

Before setting up PipelineGuard, ensure that the following requirements are available.

### Development Environment

| Requirement | Purpose |
|---|---|
| Python 3.10 or later | Runs the PipelineGuard Python package. |
| Visual Studio Code | Development and source-code editing. |
| Git | Source-code version control. |
| PowerShell | Running development and packaging commands. |
| Python build tools | Building the Python wheel. |

### Databricks Environment

| Requirement | Purpose |
|---|---|
| Databricks workspace | Hosts PipelineGuard workloads. |
| Databricks compute | Executes notebooks and Python workloads. |
| Unity Catalog | Provides centralized governance. |
| Unity Catalog Volumes | Stores project files and wheel packages. |
| Delta Lake | Stores operational data. |
| Databricks Vector Search | Provides vector-based knowledge retrieval. |
| Approved AI model endpoint | Supports chatbot response generation and embeddings. |

The availability and configuration of individual Databricks services depend on workspace permissions and enabled features.

## 3. Project Structure

The PipelineGuard source repository follows a modular structure.

```text
pipelineguard/
├── docs/
├── resources/
├── runbooks/
├── scripts/
├── src/
│   └── pipelineguard/
│       ├── agent/
│       ├── common/
│       ├── detection/
│       ├── entrypoints/
│       ├── evaluation/
│       ├── ingestion/
│       ├── lakehouse/
│       ├── mcp/
│       └── retrieval/
├── tests/
├── databricks.yml
├── pyproject.toml
├── requirements.txt
└── README.md
```

### Important Directories

| Directory | Responsibility |
|---|---|
| `docs/` | Architecture, setup, deployment, operations, security, and troubleshooting documentation. |
| `resources/` | Databricks job configuration files. |
| `runbooks/` | Technical troubleshooting and operational knowledge. |
| `scripts/` | Utility and automation scripts. |
| `src/pipelineguard/` | Main Python package implementation. |
| `tests/` | Unit and integration tests. |

## 4. Python Environment Setup

Verify that Python is installed.

On Windows PowerShell:

```powershell
py --version
```

The expected version should be Python 3.10 or later.

Create a virtual environment from the project root:

```powershell
py -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use an approved execution policy for the current user or activate the environment through another supported terminal.

Verify the Python environment:

```powershell
python --version
```

If the `python` command is not associated correctly on Windows, use the `py` launcher.

## 5. Install Project Dependencies

Install the project dependencies using the requirements file.

```powershell
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

Verify installed packages:

```powershell
py -m pip list
```

The `requirements.txt` file should contain the external dependencies required by the project.

Avoid installing unnecessary packages because they increase dependency conflicts and deployment complexity.

## 6. Configure Project Metadata

PipelineGuard uses `pyproject.toml` for Python package configuration.

Example configuration:

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "pipelineguard"
version = "0.1.0"
description = "PipelineGuard Data Engineering and Monitoring Package"
requires-python = ">=3.10"

[tool.setuptools.packages.find]
where = ["src"]
```

### Configuration Explanation

| Setting | Purpose |
|---|---|
| `build-system` | Defines the Python package build backend. |
| `setuptools` | Discovers and packages Python modules. |
| `name` | Defines the package name. |
| `version` | Defines the package version. |
| `requires-python` | Defines the minimum supported Python version. |
| `where = ["src"]` | Tells setuptools that the Python package is under the `src` directory. |

The source package is located under:

`src/pipelineguard/`

## 7. Databricks Workspace Configuration

PipelineGuard uses Databricks for data processing, operational monitoring, and AI-based retrieval.

Before running the workloads, verify:

- Workspace access is available.
- The required compute environment is available.
- Unity Catalog is enabled.
- Required schemas and Volumes exist.
- The execution identity has the necessary permissions.
- Required Databricks APIs and services are accessible.

### Databricks Compute

Use the approved compute environment configured for the project.

When using Databricks Serverless, ensure that the implementation uses supported APIs and libraries.

Avoid relying on Spark JVM access because it is not supported in Databricks Serverless environments.

## 8. Unity Catalog Configuration

PipelineGuard uses Unity Catalog to organize and govern its data assets.

The project uses the following catalog and schemas:

| Object | Name |
|---|---|
| Catalog | `pipelineguard` |
| Bronze schema | `pipelineguard.bronze` |
| Silver schema | `pipelineguard.silver` |
| Gold schema | `pipelineguard.gold` |

Verify the catalog:

```sql
SHOW CATALOGS;
```

Verify the schemas:

```sql
SHOW SCHEMAS IN pipelineguard;
```

The schemas should be available before executing the corresponding data processing workflows.

## 9. Unity Catalog Volume Configuration

PipelineGuard uses Unity Catalog Volumes to store project files and Python wheel packages.

The configured paths are:

**Knowledge and project files**

```text
/Volumes/pipelineguard/files/project_files
```

**Python wheel packages**

```text
/Volumes/pipelineguard/files/wheels/
```

Verify that the required Volume paths exist and that the execution identity has permission to read or write the required files.

### Example Volume Commands

List project files:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files"
    )
)
```

List wheel packages:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/wheels/"
    )
)
```

The exact Volume paths depend on the Unity Catalog Volume configuration.

## 10. Knowledge Document Preparation

PipelineGuard uses Markdown and approved JSON documents as knowledge sources for its RAG chatbot.

The knowledge documents are maintained in the project repository.

### Documentation Sources

The `docs/` directory contains:

- `architecture.md`
- `deployment.md`
- `operations.md`
- `security.md`
- `setup.md`
- `troubleshooting.md`

### Runbook Sources

The `runbooks/` directory contains technical troubleshooting information for:

- Storage.
- Access.
- Compute.
- Delta Lake.
- Integration.
- Orchestration.
- PySpark.
- Schema.
- Streaming.
- Unity Catalog.

### Approved JSON Knowledge Source

The following sanitized incident history file can be used as a RAG knowledge source:

`incident_history_retrieval_safe.json`

The following file must remain separate from RAG:

`agent_evaluation.json`

It is reserved for evaluating chatbot responses.

Knowledge documents should not contain passwords, access tokens, secret values, or unnecessary sensitive information.

## 11. Python Wheel Packaging

PipelineGuard is distributed as a Python wheel.

Install the build tool:

```powershell
py -m pip install build
```

Build the wheel from the project root:

```powershell
py -m build --wheel
```

The generated wheel should be available under:

```text
dist/
```

For example:

```text
dist/pipelineguard-0.1.0-py3-none-any.whl
```

List the wheel contents:

```powershell
py -m zipfile -l dist/pipelineguard-0.1.0-py3-none-any.whl
```

The wheel contains Python package code. It does not automatically include or deploy the Markdown knowledge documents.

## 12. Upload the Wheel to Databricks

Upload the generated wheel to the configured Unity Catalog Volume:

```text
/Volumes/pipelineguard/files/wheels/
```

Example destination:

```text
/Volumes/pipelineguard/files/wheels/pipelineguard-0.1.0-py3-none-any.whl
```

Verify that the wheel is available in the Volume before installing it.

## 13. Install the Package in Databricks

Install the wheel from a Databricks notebook:

```python
%pip install --force-reinstall /Volumes/pipelineguard/files/wheels/pipelineguard-0.1.0-py3-none-any.whl
```

Restart Python after installation:

```python
dbutils.library.restartPython()
```

This ensures that the notebook uses the newly installed package version.

## 14. Initial Package Validation

After installation, verify that PipelineGuard can be imported.

```python
import pipelineguard

print("PipelineGuard package imported successfully")
```

Verify individual modules as they become implemented:

```python
from pipelineguard import ingestion
from pipelineguard import evaluation
from pipelineguard import retrieval
from pipelineguard import agent
```

An import test for a package does not prove that every workflow is configured or operational. Validate each implemented feature separately.

## 15. Initial Data Validation

Verify that the required Unity Catalog schemas are accessible.

```sql
SHOW TABLES IN pipelineguard.bronze;
SHOW TABLES IN pipelineguard.silver;
SHOW TABLES IN pipelineguard.gold;
```

Verify the centralized incident table:

```sql
SELECT *
FROM pipelineguard.gold.incidents
LIMIT 10;
```

## 16. Run the Local Sample Pipeline

From the project root, run the packaged local stages in order:

```powershell
python -m pipelineguard.entrypoints.ingest_main
python -m pipelineguard.entrypoints.silver_main
python -m pipelineguard.entrypoints.gold_main
python -m pipelineguard.entrypoints.detection_main
```

The commands use `data/source` as input and write Delta datasets under
`data/lakehouse/`. Paths can be overridden with `--source`, `--bronze`,
`--silver`, and `--gold`. Detection reads Silver `job_runs` and
`billing_usage` tables and writes failed jobs, slow runs, and cost spikes
under Gold. The paths can be overridden with `--source`, `--billing-source`,
`--target`, `--slow-target`, and `--cost-target`.

Slow-run and cost-spike detection compare each observation with prior
observations for the same job. By default, an anomaly is more than twice the
prior median after at least three prior observations. Optional absolute limits
are available with `--slow-run-threshold-seconds` and `--cost-spike-threshold`.

These commands process the repository's local sample JSON data. They do not
connect to live Databricks telemetry sources.

## 17. Fetch Live Databricks Job Runs

The Jobs API adapter collects job and task run history and writes normalized
JSON files. It writes `task_runs.json` only when task records are returned.
It uses the Databricks SDK default authentication chain; configure
credentials through an approved Databricks profile or environment variables.
Do not place access tokens in source files or command history.

Install the Databricks optional dependencies:

```powershell
py -m pip install -e ".[databricks]"
```

From the project root, fetch the last seven days into a separate directory so
the sample data remains unchanged (timestamps are Unix epoch milliseconds):

```powershell
$to = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
$from = [DateTimeOffset]::UtcNow.AddDays(-7).ToUnixTimeMilliseconds()
python -m pipelineguard.entrypoints.jobs_api_main `
  --start-time-from-ms $from `
  --start-time-to-ms $to `
  --workspace-id ws-azure-dev-01 `
  --environment dev `
  --output-dir data/live
```

`--job-id` can restrict collection to one job, and `--max-runs` limits the
number of returned runs (default: 1000). The SDK handles API pagination. If no
runs are returned, the command exits without writing files.

The adapter collects Jobs API run and task records only. Billing usage is
collected through a separate SQL warehouse adapter below; pipeline event logs
and other system-table sources remain future work.

## 18. Fetch Live Jobs Billing Usage

The billing adapter queries `system.billing.usage` and
`system.billing.list_prices` through Databricks Statement Execution. The
identity needs access to both system tables and the configured SQL warehouse.
Use the Databricks SDK default authentication chain; do not put credentials in
source files.

Set the SQL warehouse ID, then fetch the last seven days into a separate
directory:

```powershell
$env:DATABRICKS_WAREHOUSE_ID = "<warehouse-id>"
python -m pipelineguard.entrypoints.billing_main `
  --days 7 `
  --output-dir data/live-billing
```

`--warehouse-id` can be passed directly instead of setting the environment
variable. `--max-rows` defaults to 10,000; if the query exceeds that cap, it
fails instead of writing a partial dataset. Billing records can take up to
12 hours to appear. Estimated costs use Databricks list prices and are not
invoice totals or contract-discounted charges. The adapter nets usage
correction records and groups output by workspace, job, run, date, and
currency.

To run both live sources through local Bronze/Silver and detection, ingest
each JSON source into the same Bronze root before transforming:

```powershell
python -m pipelineguard.entrypoints.ingest_main --source data/live --bronze data/live-bronze
python -m pipelineguard.entrypoints.ingest_main --source data/live-billing --bronze data/live-bronze
python -m pipelineguard.entrypoints.silver_main --bronze data/live-bronze --silver data/live-silver
python -m pipelineguard.entrypoints.detection_main `
  --source data/live-silver/job_runs `
  --billing-source data/live-silver/billing_usage `
  --target data/live-gold/failed_jobs `
  --slow-target data/live-gold/slow_runs `
  --cost-target data/live-gold/cost_spikes
```

Check the number of incidents:

```sql
SELECT COUNT(*) AS total_incidents
FROM pipelineguard.gold.incidents;
```

Check incident distribution:

```sql
SELECT
    incident_type,
    COUNT(*) AS incident_count
FROM pipelineguard.gold.incidents
GROUP BY incident_type
ORDER BY incident_count DESC;
```

These queries validate access to the existing operational data.

## 19. RAG Setup Validation

The RAG workflow requires additional setup beyond installing the Python wheel.

Before running document ingestion, verify:

1. Knowledge documents are available.
2. The approved incident JSON file is accessible.
3. The evaluation JSON file is excluded.
4. The document loader can read the knowledge sources.
5. The chunking configuration is valid.
6. The embedding model endpoint is accessible.
7. The Vector Search endpoint and index are configured.
8. Required permissions are available.

After implementation, perform a test retrieval using a question from one of the runbooks.

Example question:

"What permissions are required to access a Unity Catalog external location?"

The retrieved chunks should contain relevant information from the Unity Catalog and access runbooks.

## 20. Common Setup Considerations

| Issue | What to verify |
|---|---|
| Python command not recognized | Verify Python installation and use the `py` launcher on Windows. |
| Dependency installation failure | Check Python version and dependency compatibility. |
| Wheel build failure | Verify `pyproject.toml` and the source package structure. |
| Package import failure | Verify wheel contents and installation location. |
| Volume access failure | Check Unity Catalog permissions. |
| Table access failure | Verify catalog, schema, table, and permissions. |
| Vector Search failure | Verify endpoint, index, model configuration, and permissions. |
| Embedding failure | Verify the configured model endpoint and access permissions. |
| Missing knowledge documents | Verify the configured source Volume path and file availability. |

## 21. Setup Completion Checklist

- [ ] Python environment is available.
- [ ] Project dependencies are installed.
- [ ] Project metadata is configured.
- [ ] Databricks workspace access is available.
- [ ] Required Unity Catalog schemas exist.
- [ ] Required Volumes are available.
- [ ] Operational tables are accessible.
- [ ] Python wheel is built successfully.
- [ ] Wheel is uploaded to the configured Volume.
- [ ] Package is installed in Databricks.
- [ ] Knowledge documents are available.
- [ ] Evaluation data is excluded from RAG.
- [ ] Vector Search configuration is available before RAG ingestion.

## 22. Related Documentation

- `docs/architecture.md`
- `docs/deployment.md`
- `docs/operations.md`
- `docs/security.md`
- `docs/troubleshooting.md`
- `runbooks/unity_catalog.md`
- `runbooks/access.md`
- `runbooks/storage.md`

## 23. Live Assistant, Production RAG, and MCP

The chat API now uses the agent tool registry. It retrieves knowledge before
response generation and exposes the same approved read-only tools through the MCP
Streamable HTTP endpoint at `/mcp/`.

### Select a Retrieval Provider

For local development, use the local SQLite vector store and Ollama:

```powershell
$env:RETRIEVAL_PROVIDER = "ollama"
$env:LLM_PROVIDER = "ollama"
```

For Databricks AI Search, configure an existing Direct Access index and the
embedding endpoint. Databricks credentials are read from environment settings;
do not place secrets in source files:

```powershell
$env:RETRIEVAL_PROVIDER = "databricks"
$env:DATABRICKS_AI_SEARCH_ENDPOINT = "<ai-search-endpoint>"
$env:DATABRICKS_AI_SEARCH_INDEX = "pipelineguard.gold.knowledge_index"
$env:DATABRICKS_EMBEDDING_ENDPOINT = "system.ai.gte-large-en"
$env:DATABRICKS_HOST = "https://<workspace-host>"
$env:DATABRICKS_BASE_URL = "https://<workspace-host>"
$env:DATABRICKS_CLIENT_ID = "<service-principal-client-id>"
$env:DATABRICKS_CLIENT_SECRET = "<service-principal-secret>"
```

`DATABRICKS_BASE_URL` and `DATABRICKS_CLIENT_ID`/`DATABRICKS_CLIENT_SECRET`
configure the AI Search client. The Databricks SDK uses its supported default
authentication chain for Jobs API and SQL calls. The serving identity needs
permission to query the configured index and embedding endpoint.

Ingest the repository runbooks and documentation into the configured index:

```powershell
python -m pipelineguard.entrypoints.knowledge_ingest_main `
  --provider databricks `
  --runbooks-dir runbooks `
  --docs-dir docs
```

The same command supports local SQLite ingestion with `--provider ollama`.
Provider selection is explicit: a Databricks retrieval error is reported and
does not silently fall back to local data. Run ingestion after approved
runbook/document changes so the index remains current.

The local UI has separate Knowledge Base, Pipeline Monitoring, and Incident
Analysis views. The knowledge view lists documents indexed in SQLite; the
monitoring view reads job-run and billing-usage aggregates from local Gold
Delta; the incident view displays local incident and alert aggregates. These
are read-only local snapshots, not live Databricks telemetry.
Set `VITE_API_BASE_URL` to the browser-reachable API URL before starting Vite
when the API is listening on a non-default port. For an API started with
`--port 8002`, use `http://127.0.0.1:8002`. This setting is only the API URL;
never put Databricks credentials in frontend configuration.

### Chat Root-Cause Investigation

In the web assistant, enter a Databricks job ID in **Investigate a job run**
and select **Investigate**. The UI sends the request through `/api/v1/chat`;
the API queries recent runs, task records, and failed-task output using the
server's Databricks identity. Responses show
a **Live Databricks evidence** indicator when a live job or incident lookup
succeeded. Users can also ask in natural language, for example, “What issues
are there in the latest Databricks job runs?” or “Investigate job 12345.”

The `/api/v1/chat` endpoint retrieves configured knowledge and invokes the
tool-enabled assistant. If a question names a job ID (for example, `job 12345`),
the API fetches recent runs and task records from the Databricks Jobs API before
producing its response. Job-specific answers report the latest run and task
statuses directly from that evidence instead of relying on the language model
to infer them. The result includes exact job/run IDs and the nearest previous
successful run when available. Run history remains capped, and answers
identify that limit rather than claiming complete history.

For failed tasks, the API requests task output by task-run ID and summarizes
recognized failure signatures as a cause and recommended next step. The answer
does not print raw stack traces. Unknown or stack-only failures are explicitly
marked as undiagnosed rather than being guessed. Detailed output is bounded
and redacted, and raw logs and notebook result data are not forwarded. Output
lookup failures and the per-response limit are reported. Some failure types,
such as pipeline-task failures, require pipeline update events instead; if task
output contains no diagnostic details, the response says so rather than
claiming a root cause.

Operational answers include the `tools_used` and `tool_failures` fields. A tool
failure is surfaced as unverified data rather than being treated as an empty
successful result. Databricks billing investigation additionally requires
`DATABRICKS_WAREHOUSE_ID` and access to `system.billing.usage` and
`system.billing.list_prices`. Reported costs are list-price estimates.

### MCP HTTP Authentication and Tools

The MCP server is mounted in the API process at:

```text
http://127.0.0.1:8000/mcp/
```

Set a high-entropy bearer token of at least 32 characters before starting the
API. Keep it in a secret manager or protected environment configuration:

```powershell
$env:MCP_BEARER_TOKEN = "<high-entropy-token>"
$env:MCP_ALLOWED_HOSTS = "localhost:*,127.0.0.1:*"
uvicorn pipelineguard.api.main:app --host 127.0.0.1 --port 8000
```

MCP clients must send `Authorization: Bearer <token>`. Requests without a
configured token receive `503`; missing or invalid credentials receive `401`.
Set `MCP_ALLOWED_HOSTS` to the exact deployment host(s) and `MCP_ALLOWED_ORIGINS`
to approved browser origins when applicable. Use HTTPS for non-local
deployments.

The allowlisted tools are read-only:

| Tool | Purpose |
|---|---|
| `search_knowledge` | Retrieve runbook and documentation evidence. |
| `get_job_runs` | Fetch recent runs and task failures for one job ID. |
| `get_incidents` | Derive recent open job/task failures from Jobs API history. |
| `get_billing_summary` | Summarize bounded billing usage by currency. |

This deployment uses a shared service bearer token and the server's Databricks
identity; it does not propagate per-user identity. Limit the token to trusted
MCP clients, grant the service identity only the required read permissions, and
do not expose the HTTP listener publicly without a managed identity-aware
gateway.
