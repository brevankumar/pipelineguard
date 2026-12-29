# PipelineGuard Architecture

## 1. Overview

PipelineGuard is a data observability and operational monitoring platform designed to monitor data engineering pipelines, detect operational incidents, and help engineers understand and troubleshoot pipeline issues.

The platform uses Databricks, Unity Catalog, Delta Lake, Python, SQL, and AI-based retrieval to provide operational visibility and technical guidance.

PipelineGuard has the following major capabilities:

- Pipeline event ingestion.
- Data quality and pipeline failure detection.
- Centralized incident storage.
- Operational monitoring and reporting.
- AI-powered technical assistance using Retrieval-Augmented Generation (RAG).
- Secure tool access through Model Context Protocol (MCP).
- Evaluation of AI-generated responses.

The AI chatbot provides explanations, operational information, and troubleshooting guidance. It does not implement Root Cause Analysis (RCA).

## 2. High-Level Architecture

PipelineGuard is organized into multiple layers.

1. Data ingestion layer.
2. Data processing and storage layer.
3. Detection and incident management layer.
4. Retrieval and knowledge layer.
5. AI agent and chatbot layer.
6. Evaluation layer.
7. MCP integration layer.

Each layer has a separate responsibility.

## 3. Architecture Diagram

```mermaid
flowchart TD
    A[Databricks Jobs and Pipelines] --> B[Ingestion Layer]
    B --> C[Bronze Layer]
    C --> D[Silver Layer]
    D --> E[Gold Layer]

    E --> F[Detection Engine]
    F --> G[Centralized Incidents]

    H[Markdown Documentation and Runbooks] --> I[Document Loader]
    J[Safe Incident History JSON] --> I

    I --> K[Document Chunking]
    K --> L[Embedding Generation]
    L --> M[Databricks Vector Search]

    G --> N[SQL Query Tools]
    M --> O[RAG Retrieval]

    P[User Question] --> Q[AI Agent and Guardrails]
    Q --> R[Intent Routing]

    R --> N
    R --> O

    N --> S[Response Generation]
    O --> S

    S --> T[Structured Chatbot Response]

    U[Evaluation Framework] --> V[Response Evaluation]
    W[External MCP Clients] --> X[MCP Server]
    X --> Q
```

## 4. Data Ingestion Layer

The ingestion layer collects operational information from Databricks and other approved sources.

Typical information includes:

- Job execution information.
- Pipeline execution events.
- Task execution details.
- Data quality results.
- Billing and usage information.
- System table records.

The ingestion package contains modules responsible for collecting information from different sources.

Relevant modules:

- `ingestion/jobs_api.py`
- `ingestion/system_tables.py`
- `ingestion/pipeline_events.py`
- `ingestion/billing.py`
- `ingestion/sample_source.py`

The ingestion layer stores collected information in the Bronze layer.

## 5. Data Processing and Storage Layer

PipelineGuard uses the Medallion Architecture to organize operational data.

### Bronze Layer

The Bronze layer stores ingested source data.

Responsibilities:

- Preserve source information.
- Maintain raw operational records.
- Provide an initial storage layer for downstream processing.

### Silver Layer

The Silver layer contains cleaned and standardized operational data.

Responsibilities:

- Clean incoming records.
- Standardize column names and data types.
- Handle missing or invalid values.
- Prepare records for detection and reporting.

### Gold Layer

The Gold layer contains processed information for operational monitoring and consumption.

Responsibilities:

- Store consolidated operational information.
- Maintain centralized incident records.
- Support reporting and SQL-based chatbot queries.

The centralized incident table is:

`pipelineguard.gold.incidents`

The table stores detected incidents such as:

- DATA_QUALITY_FAILURE
- TASK_FAILURE
- ALERT
- JOB_FAILURE

## 6. Detection and Incident Management Layer

The detection layer evaluates operational data and identifies configured failure conditions.

Examples include:

- Data quality failures.
- Failed Databricks tasks.
- Failed jobs.
- Operational alerts.

Detected incidents are stored centrally in the Gold layer.

The chatbot can query these records through approved SQL tools to answer questions such as:

- How many incidents were detected?
- How many job failures occurred?
- What types of incidents exist?
- Which incidents were recorded?
- How many incidents were detected during a particular period?

The detection and incident management components are separate from the RAG knowledge retrieval process.

## 7. Retrieval and Knowledge Layer

The retrieval layer provides technical knowledge to the AI chatbot.

It uses Retrieval-Augmented Generation (RAG) to retrieve relevant information from documentation and approved historical incident examples.

### Knowledge Sources

The knowledge base includes:

**Markdown documentation**

- Architecture documentation.
- Setup instructions.
- Deployment instructions.
- Operations documentation.
- Security documentation.
- Troubleshooting documentation.

**Runbooks**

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

**Safe incident history**

The sanitized `incident_history_retrieval_safe.json` file can provide historical incident examples and operational context.

The `agent_evaluation.json` file must remain outside the RAG knowledge base. It is reserved for evaluating the AI agent.

### Retrieval Package

The existing `src/pipelineguard/retrieval/` package is responsible for the RAG workflow.

| Module | Responsibility |
|---|---|
| `document_loader.py` | Loads Markdown and approved JSON knowledge documents. |
| `chunking.py` | Splits documents into smaller text chunks. |
| `embeddings.py` | Generates vector embeddings for text chunks. |
| `databricks_search.py` | Integrates with Databricks Vector Search. |
| `local_search.py` | Supports local retrieval and testing. |

### RAG Processing Flow

1. Load documentation and approved incident history.
2. Extract document content.
3. Split documents into smaller chunks.
4. Generate embeddings for each chunk.
5. Store the embeddings and associated metadata in the configured Databricks Vector Search index.
6. Receive a user's question.
7. Generate an embedding for the question.
8. Retrieve relevant knowledge chunks.
9. Provide the retrieved context to the AI agent.
10. Generate an answer grounded in the retrieved information.

The RAG implementation is a planned component of the architecture until these modules and their Databricks integrations are implemented.

## 8. AI Agent and Chatbot Layer

The AI agent coordinates the chatbot workflow.

The existing `src/pipelineguard/agent/` package contains the following modules:

| Module | Responsibility |
|---|---|
| `prompts.py` | Defines instructions for the AI agent. |
| `tools.py` | Defines approved tools that the agent can use. |
| `guardrails.py` | Validates requests and applies safety restrictions. |
| `response_schema.py` | Defines the expected structure of chatbot responses. |
| `investigator.py` | Coordinates approved diagnostic and investigation workflows. |

### Chatbot Request Processing

When a user submits a question, the chatbot follows this general workflow:

1. Receive the user's question.
2. Apply input guardrails.
3. Identify the type of question.
4. Select the appropriate data source or retrieval method.
5. Execute approved tools or retrieve relevant knowledge.
6. Generate a response using the available evidence.
7. Validate the response structure.
8. Return the answer to the user.

### Query Routing

PipelineGuard uses three main query paths.

**Path 1: SQL-based queries**

Use SQL when the question requires live or stored operational information.

Examples:

- How many incidents exist?
- How many task failures occurred?
- Show incidents from the last seven days.
- What is the count of each incident type?

**Path 2: RAG-based queries**

Use RAG when the question requires technical documentation or explanations.

Examples:

- How does Unity Catalog storage access work?
- How do I troubleshoot a Delta Lake write failure?
- What is a Databricks external location?
- How do I resolve a schema mismatch?

**Path 3: Combined SQL and RAG queries**

Use both SQL and RAG when the question requires operational data and technical documentation.

Example:

"Show the number of Unity Catalog-related incidents and explain how to troubleshoot Unity Catalog access problems."

The SQL tool retrieves the incident information.

The RAG system retrieves the relevant Unity Catalog runbook.

The AI agent combines both sources to generate a grounded answer.

## 9. MCP Integration Layer

PipelineGuard includes an MCP package to expose approved functionality to external MCP-compatible clients.

The MCP package contains:

- `mcp/server.py`
- `mcp/authentication.py`
- `mcp/authorization.py`

### MCP Server

The MCP server exposes approved PipelineGuard capabilities as tools that external clients can discover and invoke.

### Authentication

Authentication verifies the identity of the client or user requesting access.

### Authorization

Authorization determines whether the authenticated client or user is permitted to access a particular tool or operation.

MCP provides an integration interface. It does not replace the internal AI agent, RAG retrieval system, or SQL tools.

## 10. Evaluation Layer

The evaluation package measures the quality and reliability of AI-generated responses.

The existing package contains:

- `evaluation/evaluate.py`
- `evaluation/metrics.py`
- `evaluation/tracing.py`

Evaluation responsibilities include:

- Testing chatbot responses.
- Measuring response quality.
- Tracking evaluation results.
- Monitoring execution traces.
- Comparing responses against expected answers.

Evaluation datasets must remain separate from the RAG knowledge sources.

In particular, `agent_evaluation.json` is reserved for evaluation and must not be loaded into the knowledge base.

## 11. Security and Access Control

PipelineGuard uses Unity Catalog and approved access mechanisms to control data and knowledge access.

Important security practices include:

- Use approved identities and credentials.
- Apply Unity Catalog permissions.
- Restrict access to operational tables.
- Restrict access to Vector Search indexes.
- Avoid storing passwords, access tokens, and secrets in documentation.
- Exclude sensitive information from RAG documents.
- Use sanitized incident examples.
- Validate MCP authentication and authorization.
- Ensure chatbot tools only access approved resources.

The chatbot should retrieve only information that the requesting user is authorized to access.

## 12. Databricks and Unity Catalog Integration

PipelineGuard uses Databricks as its primary data and AI platform.

Unity Catalog provides centralized governance for data assets.

The project uses the following catalog and schemas:

- Catalog: `pipelineguard`
- Bronze schema: `pipelineguard.bronze`
- Silver schema: `pipelineguard.silver`
- Gold schema: `pipelineguard.gold`

The project knowledge files are maintained in the source repository and can be made available to Databricks through Unity Catalog Volumes.

The source files are stored in:

`/Volumes/pipelineguard/files/project_files`

The Python wheel is stored in:

`/Volumes/pipelineguard/files/wheels/`

Databricks Vector Search is used as the vector retrieval service for the RAG knowledge base.

The Vector Search configuration must identify the appropriate catalog, schema, index, and embedding configuration.

## 13. Deployment Architecture

PipelineGuard is developed as a modular Python package.

The package source code is maintained under:

`src/pipelineguard/`

The Python package is built into a wheel file for deployment to Databricks.

Knowledge documents are maintained separately from the Python wheel.

The wheel contains Python package code. It does not automatically deploy the Markdown runbooks or JSON knowledge files.

The deployment process therefore includes:

1. Build the Python wheel.
2. Upload the wheel to the Unity Catalog Volume.
3. Install the wheel in the Databricks environment.
4. Make the knowledge documents available through the configured Volume path.
5. Configure the required Databricks services and permissions.
6. Configure the Vector Search index and AI model access.
7. Run ingestion, detection, and retrieval workflows as required.

## 14. Component Responsibilities Summary

| Component | Main responsibility |
|---|---|
| Ingestion | Collect operational data. |
| Bronze | Store raw ingested data. |
| Silver | Clean and standardize data. |
| Gold | Store processed operational data and incidents. |
| Detection | Identify configured operational failures. |
| Incident Management | Maintain centralized incident records. |
| Retrieval | Load, chunk, embed, and retrieve knowledge. |
| Vector Search | Find relevant knowledge using vector similarity. |
| AI Agent | Coordinate chatbot requests and approved tools. |
| Guardrails | Apply input and output restrictions. |
| Evaluation | Measure chatbot quality and reliability. |
| MCP | Expose approved tools to external clients. |
| Unity Catalog | Govern data and AI-related assets. |

## 15. Related Documentation

For more information, refer to:

- `docs/setup.md`
- `docs/deployment.md`
- `docs/operations.md`
- `docs/security.md`
- `docs/troubleshooting.md`
- `runbooks/unity_catalog.md`
- `runbooks/storage.md`
- `runbooks/access.md`