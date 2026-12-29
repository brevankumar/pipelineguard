# PipelineGuard Operations Guide

## 1. Overview

This document describes the operational procedures for monitoring and maintaining PipelineGuard.

PipelineGuard provides data observability, operational incident monitoring, and AI-powered technical assistance.

The operations guide covers:

- Pipeline execution monitoring.
- Data ingestion validation.
- Bronze, Silver, and Gold layer monitoring.
- Incident monitoring.
- Data quality monitoring.
- RAG knowledge ingestion monitoring.
- Vector Search validation.
- AI chatbot monitoring.
- MCP service monitoring.
- Routine operational checks.

## 2. Operational Architecture

PipelineGuard uses multiple components that must operate correctly for the complete platform to function.

| Component | Operational responsibility |
|---|---|
| Ingestion | Collect operational data from approved sources. |
| Bronze | Store ingested records. |
| Silver | Store cleaned and standardized records. |
| Gold | Store processed operational data and incidents. |
| Detection | Identify configured operational failures. |
| Incident Management | Maintain centralized incident records. |
| Retrieval | Load and retrieve technical knowledge. |
| Vector Search | Search indexed knowledge chunks. |
| AI Agent | Coordinate chatbot requests. |
| Evaluation | Measure chatbot response quality. |
| MCP | Expose approved tools to external clients. |

## 3. Daily Operational Checks

Perform routine checks to verify that PipelineGuard is functioning correctly.

### 3.1 Databricks Workspace

Verify:

- Workspace availability.
- Compute availability.
- Unity Catalog accessibility.
- Required permissions.
- Model endpoint availability.
- Vector Search endpoint availability.

### 3.2 Pipeline Execution

Monitor the configured Databricks jobs.

Check:

- Job execution status.
- Task execution status.
- Failed tasks.
- Execution duration.
- Recent job runs.
- Missing or delayed executions.

Use the Databricks Jobs interface or approved Jobs API integration to inspect execution details.

### 3.3 Data Availability

Verify that operational data is being ingested and processed.

Check the Bronze, Silver, and Gold tables.

Example:

```sql
SHOW TABLES IN pipelineguard.bronze;
SHOW TABLES IN pipelineguard.silver;
SHOW TABLES IN pipelineguard.gold;
```

Confirm that the expected tables are accessible.

## 4. Bronze Layer Monitoring

The Bronze layer stores raw ingested operational records.

Operational checks include:

- Confirming that ingestion jobs completed.
- Verifying that expected source records arrived.
- Checking whether the latest ingestion batch is available.
- Identifying missing source data.
- Checking unexpected changes in record volume.

Example record count:

```sql
SELECT COUNT(*) AS bronze_record_count
FROM pipelineguard.bronze.<table_name>;
```

Replace `<table_name>` with the actual Bronze table name.

When investigating missing records, verify the source system and ingestion execution information.

## 5. Silver Layer Monitoring

The Silver layer contains cleaned and standardized records.

Operational checks include:

- Record count validation.
- Required field validation.
- Data type validation.
- Null value checks.
- Duplicate record checks.
- Standardization validation.

Example:

```sql
SELECT COUNT(*) AS silver_record_count
FROM pipelineguard.silver.<table_name>;
```

Check missing values in a required column:

```sql
SELECT COUNT(*) AS missing_records
FROM pipelineguard.silver.<table_name>
WHERE <required_column> IS NULL;
```

Replace the placeholder with the actual table and column names.

## 6. Gold Layer Monitoring

The Gold layer contains processed operational information used for reporting and incident monitoring.

The centralized incident table is:

`pipelineguard.gold.incidents`

Check whether the table is accessible:

```sql
SELECT *
FROM pipelineguard.gold.incidents
LIMIT 10;
```

Check the total number of incidents:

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

Check recently recorded incidents:

```sql
SELECT *
FROM pipelineguard.gold.incidents
ORDER BY <incident_timestamp_column> DESC
LIMIT 20;
```

Replace `<incident_timestamp_column>` with the actual timestamp column in the table.

## 7. Incident Monitoring

PipelineGuard maintains a centralized incident table to provide operational visibility.

Supported incident categories include:

- DATA_QUALITY_FAILURE
- TASK_FAILURE
- ALERT
- JOB_FAILURE

### Incident Count

```sql
SELECT COUNT(*) AS total_incidents
FROM pipelineguard.gold.incidents;
```

### Incident Type Distribution

```sql
SELECT
    incident_type,
    COUNT(*) AS incident_count
FROM pipelineguard.gold.incidents
GROUP BY incident_type;
```

### Incident Filtering

Filter incidents by type:

```sql
SELECT *
FROM pipelineguard.gold.incidents
WHERE incident_type = 'JOB_FAILURE';
```

Filter incidents using the appropriate timestamp column:

```sql
SELECT *
FROM pipelineguard.gold.incidents
WHERE <incident_timestamp_column> >= current_timestamp() - INTERVAL 7 DAYS;
```

The actual timestamp column and incident schema should be verified before using these queries.

## 8. Data Quality Monitoring

Data quality monitoring validates whether processed data satisfies configured quality requirements.

Common validation categories include:

### Completeness

Checks whether required fields contain values.

Example:

```sql
SELECT COUNT(*) AS missing_count
FROM pipelineguard.silver.<table_name>
WHERE <required_column> IS NULL;
```

### Uniqueness

Checks whether records contain duplicate business keys.

```sql
SELECT
    <business_key>,
    COUNT(*) AS duplicate_count
FROM pipelineguard.silver.<table_name>
GROUP BY <business_key>
HAVING COUNT(*) > 1;
```

### Validity

Checks whether values satisfy expected conditions.

```sql
SELECT COUNT(*) AS invalid_count
FROM pipelineguard.silver.<table_name>
WHERE <numeric_column> < 0;
```

### Freshness

Checks whether data has been updated within the expected period.

```sql
SELECT MAX(<updated_timestamp_column>) AS latest_update
FROM pipelineguard.silver.<table_name>;
```

Use the actual table and column names configured in the project.

## 9. RAG Knowledge Base Operations

The RAG knowledge base provides technical information to the PipelineGuard chatbot.

Its sources include:

- Markdown documentation.
- Technical runbooks.
- Sanitized incident history JSON.

The approved incident history source is:

`incident_history_retrieval_safe.json`

The evaluation dataset:

`agent_evaluation.json`

must remain outside the RAG knowledge base.

### Knowledge Document Validation

Verify that the configured Volume contains the expected files.

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files"
    )
)
```

Check the documentation directory:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files/docs"
    )
)
```

Check the runbooks directory:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files/runbooks"
    )
)
```

### Knowledge Ingestion Monitoring

When the document ingestion workflow is implemented, monitor:

- Number of source documents.
- Number of successfully loaded documents.
- Number of generated chunks.
- Number of failed documents.
- Embedding generation status.
- Vector index synchronization status.

Keep source metadata associated with each chunk so that retrieved information can be traced to its original document.

## 10. Vector Search Operations

Databricks Vector Search supports semantic retrieval from the PipelineGuard knowledge base.

Operational checks include:

- Vector Search endpoint availability.
- Index availability.
- Index synchronization status.
- Source table accessibility, when applicable.
- Embedding model availability.
- Search request success.
- Retrieval relevance.

### Retrieval Test

Use a representative technical question:

"What is the difference between a Unity Catalog storage credential and an external location?"

Verify that the retrieved chunks contain relevant content from the Unity Catalog runbook.

### Retrieval Quality

Review:

- Whether the expected document is retrieved.
- Whether retrieved chunks are relevant.
- Whether important sections are missing.
- Whether obsolete document versions are being retrieved.
- Whether metadata identifies the original document.

When documentation is updated, verify that the updated content is reflected in the retrieval index.

## 11. AI Chatbot Operations

The PipelineGuard chatbot supports three types of requests.

### SQL-Based Requests

Used for operational information stored in Databricks tables.

Examples:

- How many incidents exist?
- Show job failures.
- What are the incident counts by category?
- Show recent incidents.

### RAG-Based Requests

Used for technical documentation and explanations.

Examples:

- Explain Delta Lake schema evolution.
- How do I troubleshoot storage access?
- Explain Databricks job orchestration.

### Combined Requests

Used when the user needs operational data and technical knowledge.

Example:

"Show recent Delta-related incidents and explain the relevant troubleshooting steps."

The SQL tools retrieve the incident records.

The RAG system retrieves the relevant Delta Lake documentation.

The AI agent combines the available information into a response.

### Chatbot Operational Checks

Monitor:

- Request success and failure.
- Model endpoint availability.
- Tool execution status.
- Retrieval success.
- Response generation latency.
- Input and output validation.
- Structured response validity.

The chatbot should clearly distinguish between retrieved documentation and live operational information.

## 12. MCP Operations

The MCP integration provides access to approved PipelineGuard tools through external MCP-compatible clients.

Operational checks include:

- MCP server availability.
- Authentication success.
- Authorization success.
- Tool discovery.
- Tool execution.
- Client connectivity.
- Error handling.

Unauthorized clients should not be able to execute protected tools.

Only approved tools and operations should be exposed.

## 13. Evaluation Operations

The evaluation framework measures the quality of chatbot responses.

Monitor:

- Evaluation execution status.
- Test case results.
- Expected versus actual responses.
- Retrieval relevance.
- Response validity.
- Execution traces.
- Evaluation failures.

The evaluation dataset must remain separate from the RAG knowledge base.

The evaluation process should verify that chatbot answers are grounded in retrieved knowledge or approved operational data.

## 14. Operational Logs and Monitoring

Operational logs help engineers understand the execution status of PipelineGuard components.

Important information to monitor includes:

- Execution identifier.
- Component name.
- Execution timestamp.
- Operation status.
- Error details.
- Processing duration.
- Relevant source information.

Logs should not expose passwords, access tokens, or secret values.

Use the configured Python logging module consistently across the package.

## 15. Operational Troubleshooting

| Symptom | Areas to inspect |
|---|---|
| No new operational records | Ingestion job, source availability, and permissions. |
| Bronze data available but Silver missing | Transformation job and data validation. |
| Gold records missing | Transformation output and table permissions. |
| Unexpected incident counts | Detection configuration and source data. |
| RAG returns no results | Document ingestion, embeddings, index, and query configuration. |
| Irrelevant RAG results | Chunking, document metadata, embedding model, and retrieval configuration. |
| Chatbot cannot query incidents | SQL tool permissions and table access. |
| Chatbot cannot retrieve documentation | Vector Search endpoint, index, and access permissions. |
| Model request fails | Model endpoint and permissions. |
| MCP tool unavailable | MCP server configuration and tool registration. |

## 16. Operational Best Practices

- Monitor Databricks job execution regularly.
- Validate data availability across all Medallion layers.
- Review incident distributions.
- Keep technical documentation updated.
- Use sanitized incident examples in RAG.
- Exclude evaluation datasets from knowledge ingestion.
- Monitor Vector Search index synchronization.
- Validate chatbot responses using evaluation datasets.
- Apply least-privilege permissions.
- Maintain version control for source code and knowledge documents.
- Avoid logging secrets and sensitive information.

## 17. Daily Operations Checklist

- [ ] Databricks workspace is accessible.
- [ ] Required compute is available.
- [ ] Ingestion jobs are executing as expected.
- [ ] Bronze data is available.
- [ ] Silver data is available.
- [ ] Gold data is available.
- [ ] Incident table is accessible.
- [ ] Incident distribution is reviewed.
- [ ] Knowledge documents are available.
- [ ] Vector Search endpoint and index are accessible.
- [ ] Chatbot requests are executing successfully.
- [ ] MCP services are accessible where deployed.
- [ ] Evaluation workflow is functioning.

## 18. Related Documentation

- `docs/architecture.md`
- `docs/setup.md`
- `docs/deployment.md`
- `docs/security.md`
- `docs/troubleshooting.md`
- `runbooks/orchestration.md`
- `runbooks/delta.md`
- `runbooks/unity_catalog.md`