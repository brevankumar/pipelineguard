
# Delta Lake Troubleshooting Runbook

## 1. Purpose

This runbook provides troubleshooting procedures for Delta Lake operations in Databricks.

It covers:

- Delta transaction logs.
- ACID transactions.
- MERGE operations.
- Concurrent writes.
- Schema enforcement.
- Schema evolution.
- Optimistic concurrency control.
- Time travel.
- VACUUM and OPTIMIZE.
- Delta table performance.

---

## 2. Understanding Delta Lake

Delta Lake is a storage framework that provides ACID transactions and data reliability on top of data files.

### Important Components

#### Data Files

Delta tables store data in Parquet files.

#### Transaction Log

Delta Lake maintains transaction history in the `_delta_log` directory.

The transaction log tracks operations such as:

- File additions.
- File removals.
- Table metadata changes.
- Schema changes.
- Transaction commits.

#### ACID Transactions

Delta Lake supports:

- Atomicity
- Consistency
- Isolation
- Durability

These properties help maintain reliable table operations.

---

## 3. Error: DELTA_MERGE_UNRESOLVED_EXPRESSION

### Description

This error can occur when a MERGE operation references a source or target column that cannot be resolved.

### Common Causes

- Incorrect column names.
- Missing source columns.
- Missing target columns.
- Incorrect aliases.
- Case or naming mismatches.
- Incorrect MERGE conditions.

### Symptoms

- MERGE operation fails.
- Unresolved column exceptions.
- Analysis exceptions during query planning.

### Troubleshooting Steps

1. Inspect the source DataFrame schema.
2. Inspect the target Delta table schema.
3. Verify source and target column names.
4. Check table aliases.
5. Review the MERGE condition.
6. Verify that referenced columns exist.

### Resolution

Correct the column names and aliases.

Example:

MERGE INTO pipelineguard.gold.incidents AS target
USING source_incidents AS source
ON target.incident_id = source.incident_id

WHEN MATCHED THEN UPDATE SET
    target.status = source.status

WHEN NOT MATCHED THEN INSERT (
    incident_id,
    status
)
VALUES (
    source.incident_id,
    source.status
);

### Prevention

- Validate schemas before MERGE operations.
- Use consistent column naming.
- Test MERGE conditions before production execution.

---

## 4. Error: DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW

### Description

This problem occurs when multiple source rows match the same target row during a MERGE operation.

The source data may contain duplicate business keys.

### Common Causes

- Duplicate source records.
- Incorrect source join conditions.
- Missing deduplication.
- Multiple updates for the same target key.

### Example

Target table:

| incident_id | status |
|---|---|
| INC-1001 | OPEN |

Source data:

| incident_id | status |
|---|---|
| INC-1001 | RESOLVED |
| INC-1001 | ACKNOWLEDGED |

Both source records match the same target row.

### Troubleshooting Steps

1. Identify the MERGE key.
2. Check for duplicate source keys.
3. Inspect the source records.
4. Verify the business rules for selecting the correct record.
5. Review the MERGE condition.

### Resolution

Deduplicate source data using an appropriate business rule.

Example:

SELECT
    incident_id,
    COUNT(*) AS record_count
FROM source_incidents
GROUP BY incident_id
HAVING COUNT(*) > 1;

Choose the correct record based on a reliable timestamp, source priority or other business rule.

Do not arbitrarily remove duplicates when the records represent different legitimate events.

### Prevention

- Validate key uniqueness.
- Deduplicate source records when appropriate.
- Use reliable business keys.
- Validate source data before MERGE.

---

## 5. Error: DELTA_CONCURRENT_MODIFICATION

### Description

Concurrent modification occurs when multiple transactions attempt to modify the same Delta table and their operations conflict.

Delta Lake uses optimistic concurrency control.

### Understanding Optimistic Concurrency Control

The transaction process has three main stages:

1. Read: Identify the table version and read required data.
2. Write: Prepare new data files.
3. Validate and commit: Check for conflicting changes and commit the transaction.

If a conflicting transaction is detected, the operation may fail.

### Common Causes

- Multiple jobs updating the same table.
- Concurrent MERGE operations.
- Overlapping DELETE or UPDATE operations.
- Concurrent schema changes.
- Conflicting file modifications.

### Symptoms

- Concurrent modification exceptions.
- Transaction commit failures.
- Job failures during write operations.

### Troubleshooting Steps

1. Identify the failed transaction.
2. Inspect the target Delta table.
3. Identify other jobs writing to the same table.
4. Review job execution times.
5. Determine whether write operations overlap.
6. Check the affected table version and transaction history.
7. Identify whether operations modify overlapping data.

### Resolution

- Review concurrent write patterns.
- Schedule conflicting operations separately.
- Use appropriate write isolation and partitioning strategies.
- Retry the transaction only when the operation is safe to retry.

### Prevention

- Avoid unnecessary concurrent writes.
- Coordinate jobs that modify the same data.
- Use appropriate table partitioning where beneficial.
- Monitor transaction conflicts.

---

## 6. Schema Enforcement Failures

### Description

Schema enforcement prevents incompatible data from being written to a Delta table.

A write may fail when incoming data does not match the expected table schema.

### Common Causes

- Unexpected column data types.
- Missing required columns.
- Incompatible schema changes.
- Incorrect source data.
- Column naming differences.

### Example

Existing table:

| Column | Data Type |
|---|---|
| incident_id | STRING |
| status | STRING |
| created_at | TIMESTAMP |

Incoming DataFrame:

| Column | Data Type |
|---|---|
| incident_id | STRING |
| status | INTEGER |
| created_at | STRING |

The incoming schema is incompatible with the expected schema.

### Troubleshooting Steps

1. Inspect the target Delta table schema.
2. Inspect the incoming DataFrame schema.
3. Compare column names.
4. Compare data types.
5. Check nullability and expected values.
6. Identify the source of the schema change.

### Resolution

Correct the incoming schema.

Example:

from pyspark.sql.functions import col

df = (
    df.withColumn("status", col("status").cast("string"))
      .withColumn("created_at", col("created_at").cast("timestamp"))
)

Validate the resulting schema before writing.

### Prevention

- Define expected schemas.
- Validate incoming data.
- Monitor schema changes.
- Avoid unnecessary automatic schema changes.

---

## 7. Schema Evolution

### Description

Schema evolution allows a Delta table schema to change when supported changes are introduced.

Examples include adding new columns or performing supported type changes.

### Common Causes of Problems

- Unexpected new columns.
- Incompatible type changes.
- Incorrect schema evolution configuration.
- Changes that break downstream consumers.

### Troubleshooting Steps

1. Identify the incoming schema.
2. Inspect the existing table schema.
3. Identify added, removed or changed columns.
4. Check whether the proposed change is supported.
5. Review downstream dependencies.
6. Verify the write configuration.

### Resolution

Use controlled schema evolution.

Example:

df.write \
    .format("delta") \
    .mode("append") \
    .option("mergeSchema", "true") \
    .saveAsTable("pipelineguard.silver.example_table")

Enable schema evolution only when the new columns are expected and approved.

For MERGE operations, use the supported schema evolution syntax and configuration for the Databricks Runtime in use.

### Prevention

- Define schema contracts.
- Review schema changes before deployment.
- Test downstream compatibility.
- Avoid automatically accepting unexpected schema changes.

---

## 8. Delta Transaction Log Problems

### Description

The Delta transaction log records the operations and metadata associated with a Delta table.

Problems accessing the transaction log may prevent table reads or writes.

### Common Causes

- Missing storage permissions.
- Incorrect table location.
- Storage connectivity problems.
- Corrupted or unavailable transaction log files.
- Incorrect manual modifications to storage files.

### Troubleshooting Steps

1. Identify the affected Delta table.
2. Inspect its storage location.
3. Verify access to the table location.
4. Check whether the `_delta_log` directory is accessible.
5. Inspect the table history.
6. Review storage and authentication errors.

### Resolution

Correct the storage configuration or permissions.

Use supported Delta Lake operations to restore or manage table state.

Do not manually edit or delete transaction log files.

### Prevention

- Protect the transaction log directory.
- Use supported Delta operations.
- Avoid unmanaged modifications to table storage.
- Monitor storage access failures.

---

## 9. Delta Time Travel Problems

### Description

Time travel allows users to query previous versions of a Delta table.

### Common Causes of Problems

- Requested version does not exist.
- Historical data files have been removed.
- Incorrect timestamp or version.
- Retention and cleanup operations have removed required files.

### Troubleshooting Steps

1. Identify the table.
2. Inspect available table history.
3. Verify the requested version.
4. Check whether the historical data files remain available.
5. Review VACUUM history and retention settings.

### Example: Inspect Table History

DESCRIBE HISTORY pipelineguard.gold.incidents;

### Example: Query a Previous Version

SELECT *
FROM pipelineguard.gold.incidents
VERSION AS OF 5;

### Resolution

Use an available table version.

If required historical files have been removed, restore them from an approved backup or source when available.

### Prevention

- Define appropriate retention policies.
- Understand the effect of VACUUM.
- Maintain backups where required.
- Verify retention requirements before cleanup.

---

## 10. Performance Problem: SMALL FILES

### Description

Small-file problems occur when a Delta table contains many small data files.

This can increase file listing, metadata processing and query overhead.

### Common Causes

- Frequent small batch writes.
- Excessive partitioning.
- Very small micro-batches.
- Too many concurrent writers.
- Inefficient write patterns.

### Symptoms

- Large numbers of small Parquet files.
- Increased query planning time.
- Slow reads.
- Excessive metadata overhead.

### Troubleshooting Steps

1. Inspect the number of data files.
2. Review file sizes.
3. Check write frequency.
4. Review table partitioning.
5. Identify workloads producing small files.

### Resolution

Consider:

OPTIMIZE pipelineguard.gold.incidents;

Review supported optimized write and auto-compaction features for the Databricks environment.

### Prevention

- Avoid excessive partitioning.
- Optimize write patterns.
- Use suitable batch sizes.
- Monitor file counts and sizes.

---

## 11. Delta VACUUM Problems

### Description

VACUUM removes obsolete data files that are no longer required by retained table versions.

### Common Causes of Operational Problems

- Incorrect retention expectations.
- Historical versions are needed for time travel.
- Long-running readers require older files.
- Retention settings are misunderstood.

### Troubleshooting Steps

1. Identify the table.
2. Inspect its history.
3. Review retention settings.
4. Check whether historical files are needed.
5. Verify applicable safety checks.
6. Review the planned cleanup operation.

### Resolution

Use VACUUM only after confirming the required retention period.

Example:

VACUUM pipelineguard.gold.incidents RETAIN 168 HOURS;

This example uses a seven-day retention period. The appropriate retention must be determined by operational requirements and platform safety policies.

### Prevention

- Define retention requirements.
- Do not disable retention safety checks casually.
- Validate cleanup schedules.
- Consider time travel and recovery requirements.

---

## 12. Delta Troubleshooting Checklist

- [ ] Verify the target table.
- [ ] Inspect the table schema.
- [ ] Inspect the incoming DataFrame schema.
- [ ] Validate MERGE conditions.
- [ ] Check source key uniqueness.
- [ ] Review concurrent write activity.
- [ ] Inspect Delta transaction history.
- [ ] Verify storage permissions.
- [ ] Review table file sizes.
- [ ] Validate VACUUM retention settings.

---

## 13. Information to Capture During an Incident

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| error_code | Delta error code |
| error_message | Complete error message |
| catalog_name | Catalog containing the table |
| schema_name | Schema containing the table |
| table_name | Affected Delta table |
| operation | MERGE, UPDATE, DELETE, INSERT or OPTIMIZE |
| job_id | Databricks job identifier |
| run_id | Job execution identifier |
| table_version | Relevant Delta version, if available |
| timestamp | Time of failure |
| resolution | Verified resolution, if known |

---

## 14. Related Runbooks

- storage.md
- access.md
- schema.md
- pyspark.md
- orchestration.md

## 15. Important Notes

Delta Lake transaction conflicts, schema mismatches and storage permission failures are different problem categories.

Do not assume that every failed MERGE operation is caused by concurrency.

Inspect the actual exception, source schema, target schema, transaction history and write pattern before recommending a resolution.
