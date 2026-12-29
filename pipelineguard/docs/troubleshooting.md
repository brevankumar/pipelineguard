# PipelineGuard Troubleshooting Guide

## 1. Overview

This document describes common operational and technical problems that may occur while running PipelineGuard.

PipelineGuard uses Databricks, Unity Catalog, Delta Lake, Python, Vector Search, and AI model endpoints.

Troubleshooting is organized into the following areas:

- Python package issues.
- Databricks environment issues.
- Unity Catalog access issues.
- Volume access issues.
- Data ingestion issues.
- Bronze, Silver, and Gold processing issues.
- Delta Lake issues.
- Incident detection issues.
- Document ingestion issues.
- Chunking and embedding issues.
- Vector Search issues.
- AI chatbot issues.
- MCP integration issues.
- Evaluation issues.

## 2. Troubleshooting Approach

Use a structured approach when investigating a problem.

1. Identify the affected component.
2. Capture the error message.
3. Check the component's configuration.
4. Verify identity and permissions.
5. Validate source data or input files.
6. Check execution logs.
7. Reproduce the issue using a small test.
8. Apply an approved corrective action.
9. Verify that the component works correctly.

Do not assume that every error originates from the component where it first appears. Validate its dependencies as well.

## 3. Python Package Issues

### Issue: PipelineGuard Package Cannot Be Imported

Example error:

```text
ModuleNotFoundError: No module named 'pipelineguard'
```

Possible areas to inspect:

- Wheel installation status.
- Python environment.
- Wheel file path.
- Package structure.
- Build configuration.

Verify the installation:

```python
%pip show pipelineguard
```

Reinstall the wheel if necessary:

```python
%pip install --force-reinstall /Volumes/pipelineguard/files/wheels/pipelineguard-0.1.0-py3-none-any.whl
```

Restart Python:

```python
dbutils.library.restartPython()
```

Validate the import:

```python
import pipelineguard

print("PipelineGuard imported successfully")
```

### Issue: Updated Source Code Is Not Reflected

Possible causes:

- An older wheel is installed.
- The new wheel was not uploaded.
- The notebook Python process was not restarted.
- The wrong wheel path was used.

Recommended checks:

1. Verify the package version.
2. Verify the uploaded wheel.
3. Rebuild the wheel after source changes.
4. Reinstall the correct wheel.
5. Restart Python.

## 4. Databricks Environment Issues

### Issue: Compute Is Unavailable

Possible causes:

- Compute configuration issue.
- Workspace restrictions.
- Permission problems.
- Compute startup failure.

Recommended checks:

- Verify workspace access.
- Verify compute permissions.
- Review compute event logs.
- Check the configured runtime and dependencies.

### Issue: Unsupported Spark JVM Access

Example:

```text
Py4JJavaError
```

or an error indicating that JVM access is unavailable.

Possible cause:

The implementation uses Spark JVM functionality that is unsupported in Databricks Serverless.

Recommended action:

- Identify the JVM-dependent operation.
- Replace it with a supported Spark or Databricks API.
- Test the replacement in the actual Serverless environment.

Avoid using `spark._jvm` in Serverless implementations.

## 5. Unity Catalog Issues

### Issue: Catalog or Schema Not Found

Example:

```text
SCHEMA_NOT_FOUND
```

Possible causes:

- Incorrect catalog name.
- Incorrect schema name.
- Missing schema.
- Incorrect workspace configuration.

Verify available catalogs:

```sql
SHOW CATALOGS;
```

Verify schemas:

```sql
SHOW SCHEMAS IN pipelineguard;
```

### Issue: Permission Denied

Example:

```text
PERMISSION_DENIED
```

Possible causes:

- Missing catalog permission.
- Missing schema permission.
- Missing table permission.
- Incorrect execution identity.

Recommended checks:

- Identify the identity executing the query.
- Verify Unity Catalog grants.
- Verify catalog and schema usage permissions.
- Verify table-level access.

### Issue: Table Not Found

Verify available tables:

```sql
SHOW TABLES IN pipelineguard.gold;
```

Verify the exact table name and schema.

## 6. Unity Catalog Volume Issues

### Issue: Volume Path Not Found

Example:

```text
FileNotFoundError
```

Possible causes:

- Incorrect Volume path.
- Volume does not exist.
- Incorrect catalog or schema.
- Incorrect directory name.

Verify the configured project files:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files"
    )
)
```

Verify the wheel directory:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/wheels/"
    )
)
```

### Issue: Access Denied to Volume

Possible causes:

- Missing Volume privileges.
- Incorrect execution identity.
- Workspace access restrictions.

Verify that the executing identity has the required read or write permissions.

## 7. Data Ingestion Issues

### Issue: No New Records in Bronze

Possible causes:

- Source system unavailable.
- Ingestion job failed.
- API authentication failure.
- Incorrect source configuration.
- Incorrect ingestion time window.

Recommended checks:

1. Inspect the ingestion job status.
2. Verify source availability.
3. Check API connectivity.
4. Verify ingestion parameters.
5. Inspect ingestion logs.
6. Check the Bronze table record count.

Example:

```sql
SELECT COUNT(*) AS bronze_count
FROM pipelineguard.bronze.<table_name>;
```

### Issue: Duplicate Ingested Records

Possible causes:

- Repeated source extraction.
- Incorrect incremental ingestion logic.
- Missing deduplication.
- Incorrect source identifiers.

Recommended checks:

- Verify source record identifiers.
- Review incremental ingestion logic.
- Validate duplicate handling.
- Check whether repeated job executions are expected.

## 8. Bronze, Silver, and Gold Processing Issues

### Issue: Bronze Contains Records but Silver Is Empty

Possible causes:

- Transformation job failure.
- Incorrect input table.
- Schema mismatch.
- Invalid source records.
- Transformation filter removes all records.

Recommended checks:

- Inspect transformation job execution.
- Verify Bronze table availability.
- Review transformation filters.
- Check schema compatibility.
- Inspect error logs.

### Issue: Silver Contains Records but Gold Is Empty

Possible causes:

- Gold transformation failure.
- Incorrect source reference.
- Incorrect aggregation logic.
- Missing required input records.

Recommended checks:

- Verify Silver table access.
- Inspect Gold transformation logic.
- Validate aggregation conditions.
- Check output table configuration.

### Issue: Unexpected Record Count Changes

Compare the number of records across processing layers.

```sql
SELECT COUNT(*) AS bronze_count
FROM pipelineguard.bronze.<table_name>;
```

```sql
SELECT COUNT(*) AS silver_count
FROM pipelineguard.silver.<table_name>;
```

```sql
SELECT COUNT(*) AS gold_count
FROM pipelineguard.gold.<table_name>;
```

The counts may differ because of filtering, standardization, deduplication, and aggregation.

Investigate unexpected differences using the transformation rules.

## 9. Delta Lake Issues

### Issue: Schema Mismatch

Example:

```text
DELTA_SCHEMA_MISMATCH
```

Possible causes:

- Source schema changed.
- Incoming column data type changed.
- Required columns are missing.
- Incompatible schema evolution.

Recommended checks:

1. Inspect the source schema.
2. Inspect the target Delta table schema.
3. Identify changed columns.
4. Validate the intended schema.
5. Apply an approved schema evolution strategy.

### Issue: Concurrent Write Conflict

Example:

```text
ConcurrentModificationException
```

Possible causes:

- Multiple writers updating the same Delta table.
- Concurrent transactions.
- Conflicting file modifications.

Recommended checks:

- Inspect concurrent jobs.
- Identify overlapping write operations.
- Review the transaction behavior.
- Coordinate writes where required.

### Issue: Small File Problem

Symptoms:

- Slow reads.
- Excessive file listing.
- Poor query performance.

Possible causes:

- Frequent small writes.
- Very small output partitions.
- Inefficient write patterns.

Recommended checks:

- Inspect Delta table file statistics.
- Review write frequency.
- Review partitioning strategy.
- Consider supported file optimization techniques.

## 10. Incident Detection Issues

### Issue: Expected Incident Was Not Detected

Possible causes:

- Detection rule not configured.
- Input record missing.
- Detection condition not satisfied.
- Incorrect source table.
- Detection job failure.

Recommended checks:

1. Verify source records.
2. Verify detection job status.
3. Review configured detection conditions.
4. Check input filtering.
5. Validate the Gold incident table.

### Issue: Duplicate Incidents

Possible causes:

- Repeated processing.
- Missing idempotency.
- Duplicate source events.
- Incorrect incident identifier.

Recommended checks:

- Inspect source event identifiers.
- Verify incident uniqueness rules.
- Review processing checkpoints.
- Validate duplicate handling.

### Issue: Incident Table Is Empty

Check the table:

```sql
SELECT COUNT(*) AS total_incidents
FROM pipelineguard.gold.incidents;
```

Verify:

- Detection job execution.
- Gold table availability.
- Table permissions.
- Input operational data.

## 11. Document Ingestion Issues

### Issue: Markdown File Is Not Loaded

Possible causes:

- Incorrect Volume path.
- Missing file.
- Unsupported file extension.
- File reading error.
- Incorrect loader configuration.

Verify source files:

```python
display(
    dbutils.fs.ls(
        "/Volumes/pipelineguard/files/project_files/docs"
    )
)
```

Check that the document loader supports the expected Markdown file format.

### Issue: JSON File Cannot Be Parsed

Possible causes:

- Invalid JSON syntax.
- Unexpected JSON structure.
- Encoding issue.
- Missing required fields.

Validate the JSON file with a parser before ingestion.

Example:

```python
import json

file_path = "/Volumes/pipelineguard/files/project_files/incident_history_retrieval_safe.json"

with open(file_path, "r", encoding="utf-8") as file:
    incident_data = json.load(file)

print(type(incident_data))
```

The file access method should be adjusted to the actual execution environment and supported Volume access mechanism.

### Issue: Evaluation Data Appears in RAG Sources

Possible cause:

The document loader is reading an overly broad source directory.

Recommended action:

- Exclude `agent_evaluation.json`.
- Restrict ingestion to approved file paths.
- Validate the document inventory before embedding generation.
- Verify the final indexed document metadata.

## 12. Chunking Issues

### Issue: Relevant Information Is Split Across Chunks

Possible causes:

- Chunk size is too small.
- Chunk overlap is insufficient.
- Document headings are not preserved.
- Section boundaries are ignored.

Recommended checks:

- Review chunk size.
- Review chunk overlap.
- Preserve headings and section metadata.
- Test retrieval using questions that refer to multiple paragraphs.

### Issue: Chunks Contain Unrelated Content

Possible causes:

- Chunk size is too large.
- Multiple unrelated sections are combined.
- Document structure is not considered.

Recommended action:

Use structure-aware chunking where practical.

Keep each chunk focused on one coherent topic.

## 13. Embedding Issues

### Issue: Embedding Generation Fails

Possible causes:

- Model endpoint unavailable.
- Authentication failure.
- Incorrect model configuration.
- Unsupported input size.
- Rate limiting.

Recommended checks:

1. Verify the embedding endpoint.
2. Verify authentication.
3. Check input size.
4. Review model limits.
5. Inspect endpoint error responses.

### Issue: Embedding Dimension Mismatch

Possible cause:

The query embedding and indexed document embeddings use incompatible dimensions or model configurations.

Recommended action:

- Verify the configured embedding model.
- Verify the vector dimension.
- Ensure query and document embeddings use compatible configurations.
- Rebuild or reconfigure the index when a model change requires it.

## 14. Databricks Vector Search Issues

### Issue: Vector Search Endpoint Unavailable

Possible causes:

- Endpoint not configured.
- Endpoint unavailable.
- Insufficient permissions.
- Incorrect endpoint name.

Recommended checks:

- Verify endpoint availability.
- Verify endpoint configuration.
- Verify workspace permissions.
- Inspect service errors.

### Issue: Index Not Found

Possible causes:

- Incorrect catalog.
- Incorrect schema.
- Incorrect index name.
- Index not created.

Verify the configured fully qualified index name.

Example format:

```text
catalog.schema.index_name
```

### Issue: Index Is Out of Sync

Possible causes:

- Source Delta table changed.
- Index synchronization incomplete.
- Failed synchronization.
- Incorrect source table configuration.

Recommended checks:

- Inspect index status.
- Verify the source table.
- Review synchronization errors.
- Confirm that the latest source changes are reflected.

## 15. RAG Retrieval Issues

### Issue: No Relevant Documents Retrieved

Possible causes:

- Documents not indexed.
- Incorrect query embedding.
- Incorrect Vector Search index.
- Poor chunking.
- Missing document content.

Recommended checks:

1. Verify source documents.
2. Verify document ingestion.
3. Verify embedding generation.
4. Verify Vector Search index status.
5. Test with a known question from a runbook.

### Issue: Irrelevant Documents Retrieved

Possible causes:

- Broad document chunks.
- Similar terminology across unrelated documents.
- Poor metadata filtering.
- Incompatible embedding configuration.

Recommended checks:

- Review retrieved chunks.
- Review chunk metadata.
- Test alternative questions.
- Adjust chunking and retrieval settings.
- Verify metadata filters.

### Issue: Outdated Documentation Retrieved

Possible causes:

- Old document versions remain indexed.
- Updated documents were not ingested.
- Index synchronization has not completed.
- Version metadata is missing.

Recommended action:

- Identify the original source document.
- Verify its current version.
- Update the knowledge source.
- Refresh or synchronize the index.
- Retest retrieval.

## 16. AI Chatbot Issues

### Issue: Chatbot Returns Incorrect Operational Counts

Possible causes:

- Incorrect SQL query.
- Incorrect date filtering.
- Incorrect aggregation.
- Wrong source table.
- Missing query parameters.

Recommended checks:

- Validate the generated SQL.
- Run the query independently.
- Verify the table schema.
- Check timestamp and timezone handling.
- Compare the result with a known SQL query.

### Issue: Chatbot Gives an Answer Without Supporting Context

Possible causes:

- Retrieval failed.
- Retrieved context was not passed to the model.
- Response generation ignored retrieved content.
- Missing output validation.

Recommended checks:

- Inspect retrieval results.
- Verify context assembly.
- Review the agent prompt.
- Validate the response schema.
- Test with a known document-based question.

### Issue: Chatbot Uses RAG for a Live Count Question

Possible cause:

The query routing logic selected the wrong execution path.

Recommended action:

- Review intent classification.
- Route quantitative operational questions to SQL.
- Route documentation questions to RAG.
- Use both for combined questions.

### Issue: Tool Execution Fails

Possible causes:

- Incorrect tool configuration.
- Missing permissions.
- Invalid tool arguments.
- Dependency failure.
- Tool timeout.

Recommended checks:

- Validate tool registration.
- Validate tool input schema.
- Verify execution identity.
- Inspect tool errors.
- Test the tool independently.

## 17. MCP Issues

### Issue: MCP Client Cannot Connect

Possible causes:

- Server unavailable.
- Incorrect server configuration.
- Network connectivity problem.
- Authentication failure.

Recommended checks:

- Verify server availability.
- Verify client configuration.
- Inspect authentication errors.
- Check connectivity requirements.

### Issue: MCP Tool Is Not Available

Possible causes:

- Tool not registered.
- Tool not exposed.
- Authorization restriction.
- Incorrect client configuration.

Recommended checks:

- Verify tool registration.
- Verify exposed tool definitions.
- Check client permissions.
- Validate the server response.

### Issue: Unauthorized Tool Invocation

Possible cause:

The client does not have the required authorization.

Recommended action:

- Verify client identity.
- Verify authorization rules.
- Confirm the requested operation is permitted.
- Do not bypass authorization restrictions.

## 18. Evaluation Issues

### Issue: Evaluation Dataset Cannot Be Loaded

Possible causes:

- Incorrect file path.
- Invalid JSON.
- Missing evaluation fields.
- File access restrictions.

Verify the evaluation file independently.

Do not solve this issue by adding the evaluation dataset to the RAG source directory.

### Issue: Evaluation Results Are Inconsistent

Possible causes:

- Model response variability.
- Changing knowledge sources.
- Different retrieval results.
- Different model configuration.
- Inconsistent evaluation criteria.

Recommended checks:

- Use a consistent evaluation dataset.
- Record model and retrieval configuration.
- Review expected answers.
- Compare results under the same test conditions.

## 19. Troubleshooting Information to Capture

When recording a technical issue, capture:

| Field | Description |
|---|---|
| Issue ID | Unique issue identifier. |
| Component | Affected PipelineGuard component. |
| Environment | Development, testing, or production. |
| Timestamp | When the issue occurred. |
| Error message | Actual error information. |
| Execution ID | Related job or workflow identifier. |
| Source | Relevant table, document, or service. |
| Observed behavior | What happened. |
| Expected behavior | What should have happened. |
| Diagnostic checks | Checks performed. |
| Resolution status | Current resolution status. |

Do not include secrets or unnecessary sensitive information in troubleshooting records.

## 20. Troubleshooting Best Practices

- Capture the exact error message.
- Verify permissions before changing configuration.
- Check dependencies of the affected component.
- Use small reproducible tests.
- Validate SQL independently.
- Inspect retrieved RAG chunks before changing prompts.
- Preserve document metadata.
- Keep evaluation datasets separate from knowledge sources.
- Test package updates in a controlled environment.
- Record successful corrective actions in the appropriate runbook.

## 21. Related Documentation

- `docs/architecture.md`
- `docs/setup.md`
- `docs/deployment.md`
- `docs/operations.md`
- `docs/security.md`
- `runbooks/access.md`
- `runbooks/compute.md`
- `runbooks/delta.md`
- `runbooks/storage.md`
- `runbooks/unity_catalog.md`
- `runbooks/pyspark.md`