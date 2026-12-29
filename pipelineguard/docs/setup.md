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

## 16. RAG Setup Validation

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

## 17. Common Setup Considerations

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

## 18. Setup Completion Checklist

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

## 19. Related Documentation

- `docs/architecture.md`
- `docs/deployment.md`
- `docs/operations.md`
- `docs/security.md`
- `docs/troubleshooting.md`
- `runbooks/unity_catalog.md`
- `runbooks/access.md`
- `runbooks/storage.md`