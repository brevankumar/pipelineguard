# Structured Streaming Troubleshooting Runbook

## 1. Purpose

This runbook describes common Apache Spark Structured Streaming problems in Databricks.

Structured Streaming processes continuously arriving data from sources such as:

- Azure Event Hubs.
- Apache Kafka.
- Cloud storage.
- Delta tables.
- Other supported streaming sources.

PipelineGuard uses this knowledge to help users troubleshoot streaming query failures, checkpoint problems, data delays, duplicate processing, and late-arriving events.

## 2. Structured Streaming Overview

Structured Streaming is Spark's scalable stream-processing engine.

It processes incoming data incrementally using Spark SQL and DataFrame APIs.

Typical streaming architecture:

```text
Streaming Source
      |
      v
ReadStream
      |
      v
DataFrame Transformations
      |
      v
Watermark / Aggregation
      |
      v
WriteStream
      |
      v
Streaming Sink
      |
      v
Checkpoint Storage
```

Important concepts:

| Component | Responsibility |
|---|---|
| Source | Provides incoming streaming records |
| Sink | Receives processed records |
| Trigger | Controls when processing runs |
| Micro-batch | Processes a small batch of available streaming data |
| Checkpoint | Stores streaming progress and recovery information |
| Offset | Tracks source progress |
| Watermark | Defines how long the engine tracks event-time state for late data |
| State store | Maintains intermediate state for stateful operations |
| Output mode | Defines how processed results are written |

## 3. Common Streaming Failures

### 3.1 STREAMING_QUERY_FAILED

**Description**

A Structured Streaming query terminates because of an error during source reading, transformation, state processing, or sink writing.

**Common causes**

- Source unavailable.
- Invalid transformations.
- Schema mismatch.
- Checkpoint failure.
- Authentication failure.
- Sink write failure.
- State store error.
- Network interruption.

**Troubleshooting**

1. Identify the failed streaming query.
2. Review the streaming query exception.
3. Check source connectivity.
4. Inspect the last successfully processed batch.
5. Verify checkpoint availability.
6. Review the transformation logic.
7. Check the sink table or destination.
8. Review authentication and permissions.
9. Restart the query only after identifying the failure.

### 3.2 CHECKPOINT_LOCATION_ERROR

**Description**

A streaming query cannot read from or write to its configured checkpoint location.

**Common causes**

- Checkpoint path does not exist.
- Storage permissions are missing.
- Storage service is unavailable.
- Incorrect checkpoint path.
- Checkpoint directory was deleted.
- Multiple queries incorrectly share a checkpoint location.

**Troubleshooting**

1. Verify the checkpoint path.
2. Confirm storage availability.
3. Check read and write permissions.
4. Verify the configured storage credential.
5. Check whether the checkpoint directory was deleted.
6. Confirm that each independent streaming query has its own checkpoint location.
7. Review storage logs.

**Important**

Do not delete a production checkpoint directory as a routine troubleshooting step.

Checkpoint data contains information required for query recovery and source progress tracking.

Deleting or replacing it can cause data to be reprocessed, skipped, or otherwise handled differently depending on the source and sink.

### 3.3 STREAMING_OFFSET_ERROR

**Description**

A streaming query encounters a problem while tracking or reading source offsets.

Offsets identify the progress of a streaming source.

**Common causes**

- Source offset no longer available.
- Kafka retention removed required records.
- Invalid starting offset configuration.
- Checkpoint and source state are inconsistent.
- Source service unavailable.

**Troubleshooting**

1. Identify the streaming source.
2. Inspect the last committed offsets.
3. Check source retention settings.
4. Verify the availability of required source records.
5. Inspect checkpoint consistency.
6. Review the source-specific offset configuration.
7. Determine whether data recovery or replay is required.

Do not assume that restarting the query will recover missing source data.

### 3.4 STREAMING_LAG

**Description**

A streaming query processes incoming data more slowly than new records arrive.

This causes a growing processing backlog.

**Common causes**

- High incoming event volume.
- Slow transformations.
- Insufficient processing resources.
- Expensive joins or aggregations.
- Slow sink writes.
- External service delays.
- Data skew.

**Troubleshooting**

1. Inspect the streaming query progress.
2. Compare input rows per second with processed rows per second.
3. Review batch processing duration.
4. Inspect source backlog or consumer lag where available.
5. Check Spark UI stages.
6. Review shuffle and task execution metrics.
7. Inspect sink write performance.
8. Optimize expensive transformations.
9. Evaluate processing capacity.

Useful monitoring metrics:

| Metric | Meaning |
|---|---|
| inputRowsPerSecond | Incoming records per second |
| processedRowsPerSecond | Processed records per second |
| numInputRows | Records processed in a batch |
| batchDuration | Total batch processing duration |
| source backlog | Unprocessed records available at the source |
| stateOperators | Stateful processing statistics |

### 3.5 LATE_ARRIVING_DATA

**Description**

Events arrive later than their event timestamps indicate.

For example, an event generated at 10:00 AM may reach the streaming application at 10:20 AM.

**Common causes**

- Network delays.
- Source-system delays.
- Event buffering.
- Producer retries.
- Out-of-order event delivery.

**Troubleshooting**

1. Inspect event timestamps.
2. Compare event time with processing time.
3. Review the configured watermark.
4. Determine whether late records are expected.
5. Verify the aggregation window.
6. Review the business requirements for late-data handling.

Example:

```python
from pyspark.sql.functions import (
    col,
    window,
    sum
)

result = streaming_df \
    .withWatermark("event_time", "10 minutes") \
    .groupBy(
        window(col("event_time"), "5 minutes"),
        col("customer_id")
    ) \
    .agg(
        sum("amount").alias("total_amount")
    )
```

A watermark of 10 minutes allows the engine to manage event-time state based on its lateness threshold. It does not guarantee that every event arriving within exactly 10 minutes will be processed in every circumstance.

### 3.6 WATERMARK_CONFIGURATION_ERROR

**Description**

A watermark is missing, incorrectly configured, or does not match the application's event-time requirements.

**Common causes**

- Incorrect event-time column.
- Wrong timestamp data type.
- Watermark duration too short.
- Incorrect event-time assumptions.
- Missing watermark for stateful operations that require one.

**Troubleshooting**

1. Verify the event-time column.
2. Check its data type.
3. Review the watermark duration.
4. Understand the expected event lateness.
5. Check the aggregation window.
6. Validate state retention requirements.
7. Test with representative late-arriving events.

A watermark controls state cleanup and late-data handling for supported operations. It should be selected based on the application's requirements.

### 3.7 STREAMING_SCHEMA_CHANGE

**Description**

The schema of incoming streaming data changes after the streaming query has been created.

**Common causes**

- Source adds a column.
- Source removes a column.
- Data type changes.
- JSON structure changes.
- Source table schema changes.

**Troubleshooting**

1. Inspect the incoming schema.
2. Compare it with the expected schema.
3. Identify the changed fields.
4. Review source-system changes.
5. Verify whether schema evolution is supported by the source and sink.
6. Validate checkpoint compatibility.
7. Test the updated streaming query before production deployment.

Refer to `schema.md` for detailed schema troubleshooting.

### 3.8 STREAMING_SINK_FAILURE

**Description**

The streaming query cannot write processed records to its destination.

Examples include Delta tables, cloud storage, and external sinks.

**Common causes**

- Missing write permissions.
- Storage unavailable.
- Target table missing.
- Schema mismatch.
- Concurrent write conflicts.
- External sink unavailable.

**Troubleshooting**

1. Identify the configured sink.
2. Review the sink error message.
3. Verify target availability.
4. Check storage or table permissions.
5. Inspect the output schema.
6. Review concurrent writes.
7. Check network connectivity.
8. Validate the sink configuration.

### 3.9 STATE_STORE_ERROR

**Description**

A streaming query fails while managing state for stateful operations.

Examples include:

- Aggregations.
- Stream-stream joins.
- Deduplication.
- Stateful processing.

**Common causes**

- State store failure.
- Large state size.
- Storage issues.
- Incompatible stateful query changes.
- Memory pressure.
- Incorrect watermark configuration.

**Troubleshooting**

1. Identify the stateful operation.
2. Inspect the state store error.
3. Review state row counts.
4. Check memory and disk pressure.
5. Review watermark configuration.
6. Inspect checkpoint availability.
7. Check whether the query definition changed.
8. Verify the supported state store configuration.

### 3.10 DUPLICATE_STREAMING_RECORDS

**Description**

The streaming destination contains duplicate records that should have been processed only once according to the application's requirements.

**Common causes**

- Non-idempotent sink writes.
- Reprocessing after checkpoint loss.
- Incorrect deduplication logic.
- Duplicate source events.
- Incorrect transaction or batch handling.

**Troubleshooting**

1. Identify the business key or event identifier.
2. Check whether the source itself contains duplicates.
3. Review checkpoint history.
4. Inspect the sink write implementation.
5. Verify whether batch operations are idempotent.
6. Review deduplication logic.
7. Check whether recovery or replay caused reprocessing.

Exactly-once processing depends on the source, sink, and processing semantics. Do not assume every streaming integration provides end-to-end exactly-once guarantees.

### 3.11 STREAMING_TRIGGER_CONFIGURATION_ERROR

**Description**

A streaming query does not execute according to its expected trigger configuration.

**Common causes**

- Incorrect processing-time trigger.
- Incorrect available-now configuration.
- Query stopped unexpectedly.
- Incorrect job orchestration.
- Trigger configuration not supported by the selected execution mode.

**Troubleshooting**

1. Review the configured trigger.
2. Check the streaming query status.
3. Verify job scheduling.
4. Inspect execution history.
5. Confirm that the trigger is supported by the source and runtime.
6. Check whether the query was intentionally stopped.

## 4. Structured Streaming Monitoring

Use streaming query progress information to understand the current execution state.

Example:

```python
for query in spark.streams.active:
    print(query.id)
    print(query.name)
    print(query.status)
    print(query.lastProgress)
```

Important monitoring fields:

| Field | Description |
|---|---|
| id | Unique streaming query identifier |
| name | Streaming query name |
| status | Current query status |
| batchId | Latest processed micro-batch identifier |
| inputRowsPerSecond | Incoming processing rate |
| processedRowsPerSecond | Actual processing rate |
| batchDuration | Batch execution duration |
| sources | Source-level progress information |
| sink | Sink progress information |
| stateOperators | Stateful processing metrics |

The availability of individual progress fields depends on the source, sink, and query configuration.

## 5. Streaming Troubleshooting Checklist

- [ ] Streaming query identified.
- [ ] Query status checked.
- [ ] Source connectivity verified.
- [ ] Sink availability verified.
- [ ] Checkpoint location validated.
- [ ] Source offsets reviewed.
- [ ] Input and processing rates compared.
- [ ] Batch duration inspected.
- [ ] Event timestamps validated.
- [ ] Watermark configuration checked.
- [ ] Schema changes reviewed.
- [ ] State store health checked.
- [ ] Duplicate records investigated.
- [ ] Recovery and replay safety evaluated.

## 6. Incident Information to Capture

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| query_id | Streaming query identifier |
| query_name | Streaming query name |
| source_type | Kafka, Event Hubs, Delta, or other source |
| sink_type | Delta, cloud storage, or other destination |
| checkpoint_location | Checkpoint path, excluding sensitive information |
| batch_id | Latest affected micro-batch |
| error_type | Streaming failure category |
| error_message | Sanitized error message |
| input_rows_per_second | Incoming data rate |
| processed_rows_per_second | Processing rate |
| batch_duration | Batch execution duration |
| watermark | Configured watermark, if applicable |
| timestamp | Time of failure |
| resolution_status | Current incident status |
| resolution | Action taken to resolve the issue |

## 7. Security and Operational Considerations

- Use dedicated checkpoint locations for independent streaming queries.
- Protect checkpoint storage with appropriate permissions.
- Do not expose credentials in streaming logs.
- Monitor source retention and backlog.
- Validate recovery behavior before deleting or replacing checkpoints.
- Confirm sink idempotency and replay behavior.
- Monitor long-running queries and processing delays.
- Test schema changes before production deployment.

## 8. Related Runbooks

- `integration.md` — Event Hubs, APIs, and external service connectivity.
- `storage.md` — Checkpoint and cloud storage access.
- `schema.md` — Streaming source schema changes.
- `compute.md` — Spark resource and execution problems.
- `delta.md` — Delta Lake sink and transaction failures.
- `orchestration.md` — Job scheduling and workflow execution.