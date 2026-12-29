# PipelineGuard Deployment Guide

## 1. Overview

This document describes the deployment process for PipelineGuard in a Databricks environment.

PipelineGuard is developed as a modular Python package and deployed to Databricks using Python wheel files.

The deployment process covers:

- Python package preparation.
- Wheel generation.
- Wheel upload to Unity Catalog Volumes.
- Package installation in Databricks.
- Knowledge document deployment.
- Databricks job configuration.
- RAG component deployment.
- Deployment validation.
- Version management.

The Python package and RAG knowledge documents are deployed separately because the wheel does not automatically contain the project documentation and JSON knowledge files.

## 2. Deployment Architecture

PipelineGuard deployment has two primary deliverables.

### Python Package

Contains the Python source code required for:

- Data ingestion.
- Data processing.
- Incident detection.
- Evaluation.
- Document loading.
- Chunking.
- Embedding generation.
- Vector Search integration.
- AI agent functionality.
- MCP integration.

The package is built into a Python wheel.

### Knowledge Documents

Contains the documentation and approved historical incident information used by the RAG chatbot.

Knowledge sources include:

- Architecture documentation.
- Setup documentation.
- Deployment documentation.
- Operations documentation.
- Security documentation.
- Troubleshooting documentation.
- Technical runbooks.
- Sanitized incident history JSON.

These files must be made available separately through the configured Unity Catalog Volume.

## 3. Deployment Prerequisites

Before deployment, verify the following:

| Requirement | Purpose |
|---|---|
| Databricks workspace | Hosts the deployed workloads. |
| Unity Catalog | Governs data and deployment assets. |
| Python wheel | Contains the PipelineGuard package. |
| Unity Catalog Volumes | Stores wheel and knowledge files. |
| Databricks compute | Executes PipelineGuard workloads. |
| Required permissions | Allows package installation and data access. |
| Databricks job configuration | Defines automated workload execution. |
| Vector Search endpoint and index | Supports RAG retrieval. |
| Approved model endpoints | Supports embedding and chatbot generation. |

## 4. Build the Python Wheel

Build the package from the project root directory.

Install the build dependency:

```powershell
py -m pip install build
```

Build the wheel:

```powershell
py -m build --wheel
```

The generated package should be available under:

```text
dist/
```

Example:

```text
dist/pipelineguard-0.1.0-py3-none-any.whl
```

### Validate the Wheel

List the contents:

```powershell
py -m zipfile -l dist/pipelineguard-0.1.0-py3-none-any.whl
```

Verify that the expected Python package modules are included.

A successful wheel build does not automatically verify that all application workflows work correctly.

## 5. Upload the Wheel to Unity Catalog Volume

PipelineGuard uses the following Volume for wheel deployment:

```text
/Volumes/pipelineguard/files/wheels/
```

Upload the generated wheel to this location.

Example:

```text
/Volumes/pipelineguard/files/wheels/pipelineguard-0.1.0-py3-none-any.whl
```

Verify the uploaded file from a Databricks notebook:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/wheels/"
    )
)
```

The execution identity must have the required Volume permissions.

## 6. Install the Python Package

Install the wheel in the Databricks notebook environment.

```python
%pip install --force-reinstall /Volumes/pipelineguard/files/wheels/pipelineguard-0.1.0-py3-none-any.whl
```

Restart the Python environment:

```python
dbutils.library.restartPython()
```

This ensures that the updated package is loaded by the notebook.

### Verify Package Installation

```python
import pipelineguard

print("PipelineGuard installed successfully")
```

As additional modules become available, validate their imports separately.

## 7. Deploy Knowledge Documents

The RAG knowledge documents are deployed independently of the Python wheel.

The project knowledge files are maintained in:

- `docs/`
- `runbooks/`
- `incident_history_retrieval_safe.json`

The configured source Volume is:

```text
/Volumes/pipelineguard/files/project_files
```

Upload the required Markdown documents and approved JSON knowledge source to the configured Volume location.

Maintain a predictable directory structure.

Example:

```text
project_files/
├── docs/
│   ├── architecture.md
│   ├── setup.md
│   ├── deployment.md
│   ├── operations.md
│   ├── security.md
│   └── troubleshooting.md
├── runbooks/
│   ├── storage.md
│   ├── access.md
│   ├── compute.md
│   ├── delta.md
│   ├── integration.md
│   ├── orchestration.md
│   ├── pyspark.md
│   ├── schema.md
│   ├── streaming.md
│   └── unity_catalog.md
└── incident_history_retrieval_safe.json
```

Do not include `agent_evaluation.json` in the RAG source directory.

### Verify Knowledge Files

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files/docs"
    )
)
```

Verify the runbooks:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files/runbooks"
    )
)
```

Verify the approved incident history file:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files"
    )
)
```

## 8. Deploy Databricks Job Configurations

PipelineGuard maintains job configuration files under:

```text
resources/
```

The configuration files include:

| Configuration file | Responsibility |
|---|---|
| `ingestion_job.yml` | Defines ingestion job configuration. |
| `transformation_job.yml` | Defines transformation job configuration. |
| `detection_job.yml` | Defines detection job configuration. |
| `evaluation_job.yml` | Defines evaluation job configuration. |

These configurations describe the intended job deployment.

The actual job definitions must reference valid notebook or Python entrypoints, compute settings, parameters, and permissions.

Validate all referenced paths and resource settings before deployment.

## 9. Databricks Asset Bundles

PipelineGuard includes:

```text
databricks.yml
```

This file is used to configure Databricks Asset Bundles.

Asset Bundles provide a structured approach to defining and deploying Databricks resources.

Typical resources include:

- Jobs.
- Tasks.
- Parameters.
- Compute configuration.
- Permissions.
- Deployment targets.

### Validate Bundle Configuration

From the project root, use the Databricks CLI:

```powershell
databricks bundle validate
```

### Deploy the Bundle

After successful validation:

```powershell
databricks bundle deploy
```

The deployment target must be configured in `databricks.yml`.

Do not deploy until the configured workspace, authentication, resource definitions, and permissions have been verified.

## 10. RAG Component Deployment

The RAG workflow requires the deployment and configuration of multiple components.

### Document Loader

The document loader reads Markdown and approved JSON files from the configured Volume.

### Chunking

The chunking module divides the loaded documents into smaller text segments.

Each chunk should retain metadata such as:

- Document name.
- Source path.
- Document type.
- Section heading.
- Chunk identifier.

### Embeddings

The embedding module converts text chunks into vector representations using the configured embedding model.

### Databricks Vector Search

Databricks Vector Search stores and retrieves vector representations.

Before enabling retrieval, verify:

- Vector Search endpoint availability.
- Index configuration.
- Embedding model configuration.
- Source table configuration, if using a Delta Sync index.
- Unity Catalog permissions.
- Index synchronization status.

### Retrieval Validation

Submit test questions from the deployed runbooks and verify that the retrieved chunks are relevant.

Example:

"What permissions are required to access a Unity Catalog Volume?"

The retrieval result should contain relevant content from the access and Unity Catalog documentation.

The RAG workflow must be implemented and configured before these deployment steps can be considered complete.

## 11. AI Agent Deployment

The AI agent package coordinates chatbot execution.

Relevant modules include:

- `agent/prompts.py`
- `agent/tools.py`
- `agent/guardrails.py`
- `agent/response_schema.py`
- `agent/investigator.py`

Deployment validation should verify:

1. Agent dependencies are installed.
2. Approved tools are configured.
3. Input and output guardrails are active.
4. SQL tools can access permitted operational data.
5. RAG tools can access the configured Vector Search index.
6. The configured model endpoint is accessible.
7. Responses follow the expected response schema.

The agent should use SQL for operational data questions and RAG for documentation-based questions.

## 12. MCP Deployment

The MCP integration package exposes approved PipelineGuard functionality to external MCP-compatible clients.

Relevant modules:

- `mcp/server.py`
- `mcp/authentication.py`
- `mcp/authorization.py`

Before deployment, verify:

- MCP server configuration.
- Authentication mechanism.
- Authorization rules.
- Approved tool definitions.
- Network connectivity.
- Client access permissions.

Only approved operations should be exposed to external clients.

## 13. Evaluation Deployment

The evaluation package is deployed separately from the RAG knowledge ingestion process.

Relevant modules:

- `evaluation/evaluate.py`
- `evaluation/metrics.py`
- `evaluation/tracing.py`

Evaluation data is used to assess chatbot performance.

The `agent_evaluation.json` dataset must remain separate from the RAG knowledge base.

Validate the evaluation workflow using the configured evaluation dataset and expected response criteria.

## 14. Deployment Validation

After deployment, validate the following areas.

### Package Validation

```python
import pipelineguard

print("Package import successful")
```

### Data Validation

```sql
SELECT COUNT(*) AS total_incidents
FROM pipelineguard.gold.incidents;
```

### Incident Distribution Validation

```sql
SELECT
    incident_type,
    COUNT(*) AS incident_count
FROM pipelineguard.gold.incidents
GROUP BY incident_type
ORDER BY incident_count DESC;
```

### Knowledge File Validation

Verify that the documentation and approved JSON source are available in the configured Volume.

### Retrieval Validation

Submit representative questions and inspect the retrieved document chunks.

### Chatbot Validation

Test:

- Operational count questions.
- Incident listing questions.
- Technical runbook questions.
- Unity Catalog questions.
- Combined SQL and RAG questions.

### MCP Validation

Verify that authenticated clients can discover and invoke only authorized tools.

## 15. Version Management

PipelineGuard should use explicit package versions.

Example:

```text
pipelineguard-0.1.0-py3-none-any.whl
```

When a new package version is released:

1. Update the version in `pyproject.toml`.
2. Build the new wheel.
3. Validate the wheel contents.
4. Upload the wheel to the configured Volume.
5. Install the new version.
6. Restart Python.
7. Validate the updated modules.
8. Run relevant tests.

Avoid relying on an old notebook-installed package after source code changes.

Knowledge documents should also be version-controlled in Git.

When updating knowledge documents, ensure that the deployed Volume contains the intended version before refreshing the Vector Search index.

## 16. Deployment Troubleshooting

| Issue | Possible area to inspect |
|---|---|
| Wheel build failure | Python build dependencies and `pyproject.toml`. |
| Package installation failure | Wheel path, Python compatibility, and dependencies. |
| Old package code still executing | Reinstallation and Python restart. |
| Volume upload failure | Unity Catalog Volume permissions. |
| Job deployment failure | Bundle configuration and resource references. |
| Job execution failure | Entry point, dependencies, parameters, and compute permissions. |
| Knowledge document missing | Source Volume path and upload status. |
| Vector Search index unavailable | Endpoint, index, permissions, and synchronization. |
| Embedding generation failure | Model endpoint configuration and permissions. |
| Chatbot tool failure | Tool configuration, authentication, and authorization. |
| MCP client connection failure | Server configuration, connectivity, and authentication. |

## 17. Deployment Completion Checklist

- [ ] Python wheel built successfully.
- [ ] Wheel contents validated.
- [ ] Wheel uploaded to Unity Catalog Volume.
- [ ] Wheel installed in Databricks.
- [ ] Python environment restarted.
- [ ] Knowledge documents uploaded separately.
- [ ] Evaluation JSON excluded from RAG.
- [ ] Databricks job configurations validated.
- [ ] Asset Bundle configuration validated.
- [ ] Required Databricks jobs deployed.
- [ ] Vector Search endpoint and index configured.
- [ ] AI model endpoints accessible.
- [ ] Agent tools and guardrails validated.
- [ ] MCP authentication and authorization validated.
- [ ] Evaluation workflow validated.

## 18. Related Documentation

- `docs/architecture.md`
- `docs/setup.md`
- `docs/operations.md`
- `docs/security.md`
- `docs/troubleshooting.md`
- `runbooks/unity_catalog.md`
- `runbooks/storage.md`
- `runbooks/orchestration.md`