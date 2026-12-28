
# Compute and Spark Performance Troubleshooting Runbook

## 1. Purpose

This runbook provides troubleshooting procedures for Databricks compute and Apache Spark execution problems.

It covers:

- Driver and executor failures.
- Memory pressure.
- Out-of-memory errors.
- Spark task failures.
- Shuffle performance.
- Data skew.
- Cluster startup problems.
- Compute resource limitations.
- Job execution timeouts.

---

## 2. Understanding Spark Compute Architecture

Apache Spark uses a distributed execution architecture.

### Driver

The driver coordinates Spark application execution.

Responsibilities:

- Creates the Spark execution plan.
- Coordinates jobs and stages.
- Schedules tasks.
- Tracks executor status.
- Maintains application-level metadata.

### Executors

Executors execute tasks assigned by the driver.

Responsibilities:

- Process data partitions.
- Perform transformations.
- Execute tasks.
- Store intermediate data.
- Participate in shuffle operations.

### Tasks

A task is the smallest unit of execution in a Spark stage.

Spark distributes tasks across available executors.

### Important Note

Driver failures and executor failures have different causes.

A driver failure may affect the entire Spark application, whereas an executor failure may cause task retries or stage failures.

---

## 3. Error: OUT_OF_MEMORY

### Description

OUT_OF_MEMORY occurs when a Spark process cannot allocate the memory required to complete an operation.

It may occur on the driver or on an executor.

### Common Causes

- Large datasets loaded into memory.
- Excessive data collection to the driver.
- Large shuffle operations.
- Inefficient joins.
- Large broadcast operations.
- Too many cached DataFrames.
- Insufficient available memory.
- Large partitions.

### Symptoms

- Java heap space errors.
- Executor out-of-memory errors.
- Driver failures.
- Repeated task failures.
- Spark application termination.

### Troubleshooting Steps

1. Identify whether the failure occurred on the driver or executor.
2. Open Spark UI.
3. Inspect the failed job and stage.
4. Review executor memory utilization.
5. Review shuffle read and write sizes.
6. Inspect task input sizes.
7. Check for excessive caching.
8. Identify large collect() operations.
9. Review join strategies and broadcast operations.

### Resolution

- Avoid unnecessary collect() operations.
- Filter data before joins.
- Select only required columns.
- Review partition sizes.
- Avoid caching datasets that are not reused.
- Optimize large joins.
- Increase available compute resources when justified.

### Prevention

- Monitor executor memory.
- Monitor driver memory.
- Review Spark UI regularly.
- Avoid unnecessary data movement.
- Test large workloads before production deployment.

---

## 4. Error: DRIVER_RESTART

### Description

DRIVER_RESTART indicates that the Spark driver has restarted or become unavailable.

The driver coordinates execution of the Spark application.

### Common Causes

- Driver out-of-memory errors.
- Unexpected driver process termination.
- Resource exhaustion.
- Runtime instability.
- Application-level failures.
- Infrastructure interruptions.

### Symptoms

- Notebook execution interruption.
- Spark session disconnection.
- Job execution failure.
- Driver logs indicating termination or restart.

### Troubleshooting Steps

1. Identify the affected job and run.
2. Inspect driver logs.
3. Check driver memory utilization.
4. Review the last executed Spark operation.
5. Check whether large results were collected to the driver.
6. Review cluster or compute events.
7. Identify whether the failure is application-related or infrastructure-related.

### Resolution

- Reduce driver-side data collection.
- Avoid large driver-side operations.
- Review memory-intensive application code.
- Adjust compute configuration when appropriate.
- Retry the workload after addressing the underlying cause.

### Prevention

- Keep large-scale processing distributed.
- Avoid collecting large DataFrames.
- Monitor driver memory.
- Review driver logs after unexpected restarts.

---

## 5. Error: EXECUTOR_LOST

### Description

EXECUTOR_LOST indicates that Spark has lost an executor during application execution.

An executor may be unavailable because of resource exhaustion, process termination, or infrastructure problems.

### Common Causes

- Executor out-of-memory errors.
- Executor process termination.
- Insufficient compute resources.
- Container termination.
- Infrastructure interruptions.
- Long-running or resource-intensive tasks.

### Symptoms

- Executor lost messages.
- Failed Spark tasks.
- Repeated task retries.
- Stage execution delays.
- Reduced available executor capacity.

### Troubleshooting Steps

1. Identify the executor involved.
2. Inspect executor logs.
3. Review executor memory usage.
4. Check executor termination reasons.
5. Inspect task duration and input sizes.
6. Review shuffle operations.
7. Check compute event logs.
8. Determine whether the executor loss is recurring.

### Resolution

- Reduce memory-intensive operations.
- Review partition sizes.
- Optimize joins and shuffles.
- Increase available resources when justified.
- Investigate infrastructure-level termination events.

### Prevention

- Monitor executor health.
- Avoid extremely large partitions.
- Review memory utilization.
- Monitor recurring executor failures.

---

## 6. Error: CLUSTER_STARTUP_DELAY

### Description

CLUSTER_STARTUP_DELAY occurs when compute resources take longer than expected to become available.

### Common Causes

- Cloud resource provisioning delays.
- Compute capacity constraints.
- Configuration problems.
- Network or infrastructure issues.
- Initialization script failures.
- Dependency installation problems.

### Symptoms

- Jobs remain pending.
- Compute startup takes longer than expected.
- Initialization scripts fail.
- Job execution begins later than scheduled.

### Troubleshooting Steps

1. Identify the affected compute resource.
2. Review the job run status.
3. Inspect cluster event logs.
4. Check initialization script execution.
5. Review dependency installation logs.
6. Check cloud resource availability.
7. Determine whether the delay is temporary or recurring.

### Resolution

- Correct invalid compute configuration.
- Fix initialization script failures.
- Validate required dependencies.
- Retry after transient infrastructure issues are resolved.

### Prevention

- Validate cluster configurations.
- Test initialization scripts.
- Monitor compute startup duration.
- Avoid unnecessary dependencies.

---

## 7. Error: RESOURCE_LIMIT

### Description

RESOURCE_LIMIT indicates that a workload has reached or exceeded an available compute resource or configured resource limit.

### Common Causes

- Insufficient compute capacity.
- Excessive memory consumption.
- CPU saturation.
- Too many concurrent workloads.
- Compute quota restrictions.
- Oversized Spark operations.

### Symptoms

- Job failures.
- Reduced task throughput.
- Compute allocation failures.
- Resource-related warnings.
- Increased job duration.

### Troubleshooting Steps

1. Identify the resource involved.
2. Review compute utilization.
3. Inspect CPU and memory usage.
4. Review concurrent workloads.
5. Check compute configuration and applicable limits.
6. Review the Spark UI for bottlenecks.

### Resolution

- Reduce unnecessary workload concurrency.
- Optimize expensive Spark operations.
- Adjust compute resources where permitted.
- Review workload scheduling.

### Prevention

- Monitor resource utilization.
- Define workload concurrency limits.
- Right-size compute resources.
- Review capacity requirements.

---

## 8. Error: MEMORY_PRESSURE

### Description

MEMORY_PRESSURE indicates that the compute environment is experiencing high memory utilization.

It may occur before an actual out-of-memory failure.

### Common Causes

- Large cached datasets.
- Large shuffle operations.
- Memory-intensive aggregations.
- Large partitions.
- Excessive concurrent tasks.
- Inefficient joins.

### Symptoms

- Increasing garbage collection activity.
- Slow Spark stages.
- Executor memory warnings.
- Increased spill to disk.
- Executor termination.

### Troubleshooting Steps

1. Review executor memory utilization.
2. Inspect Spark UI.
3. Identify memory-intensive stages.
4. Check cached datasets.
5. Review shuffle spill metrics.
6. Inspect task input sizes.
7. Identify expensive aggregations and joins.

### Resolution

- Remove unnecessary caching.
- Reduce data before aggregation.
- Optimize joins.
- Review partition sizes.
- Adjust resources when necessary.

### Prevention

- Monitor memory utilization.
- Review caching strategies.
- Avoid unnecessary data materialization.
- Test workloads with realistic data volumes.

---

## 9. Performance Problem: DATA SKEW

### Description

Data skew occurs when data is distributed unevenly across Spark partitions.

Some tasks process significantly more records than other tasks.

This can cause one or more tasks to run much longer than the rest.

### Example

A Spark stage contains 200 tasks.

- 199 tasks complete in approximately 30 seconds.
- 1 task takes approximately 30 minutes.

This may indicate an uneven distribution of data across partitions.

### Common Causes

- Highly repeated join keys.
- Uneven key distribution.
- Large amounts of data associated with a small number of keys.
- Skewed aggregation workloads.

### Symptoms

- Large differences in task duration.
- Uneven shuffle read sizes.
- A small number of long-running tasks.
- Stage completion delays.

### Troubleshooting Steps

1. Open Spark UI.
2. Identify the slow stage.
3. Compare task duration.
4. Compare shuffle read sizes.
5. Inspect partition sizes.
6. Identify frequently occurring join keys.
7. Determine whether a few keys dominate the dataset.

### Resolution

Evaluate suitable techniques:

- Adaptive Query Execution (AQE).
- Skew join optimization.
- Repartitioning.
- Pre-aggregation.
- Join strategy optimization.

Choose the technique based on the actual query plan and data distribution.

### Prevention

- Monitor task duration distribution.
- Review key cardinality.
- Inspect partition sizes.
- Enable appropriate Spark SQL optimizations.

---

## 10. Performance Problem: SHUFFLE OVERHEAD

### Description

Shuffle is the process of redistributing data between partitions during operations such as joins, groupBy and distinct.

Large shuffle operations can increase execution time and resource consumption.

### Common Causes

- Large joins.
- High-cardinality aggregations.
- Excessive repartitioning.
- Unnecessary distinct operations.
- Large intermediate datasets.

### Symptoms

- High shuffle read and write.
- Increased disk spill.
- Long-running stages.
- Increased network traffic.
- Executor memory pressure.

### Troubleshooting Steps

1. Open Spark UI.
2. Identify stages with high shuffle activity.
3. Review shuffle read and write metrics.
4. Inspect the query execution plan.
5. Check whether large datasets are shuffled unnecessarily.
6. Review join and aggregation operations.

### Resolution

- Filter before joins.
- Select only necessary columns.
- Avoid unnecessary distinct operations.
- Review partitioning.
- Use appropriate join strategies.
- Consider AQE.

### Prevention

- Monitor shuffle metrics.
- Optimize query plans.
- Avoid unnecessary repartitioning.
- Validate performance using realistic data.

---

## 11. Error: TASK_TIMEOUT

### Description

TASK_TIMEOUT indicates that a task or workload exceeded an applicable execution time limit.

The exact timeout mechanism depends on the job configuration and execution environment.

### Common Causes

- Data skew.
- Large shuffle operations.
- Slow external API calls.
- Resource contention.
- Inefficient Spark transformations.
- Slow storage operations.
- Network delays.

### Troubleshooting Steps

1. Identify the affected job and task.
2. Review task start and completion times.
3. Inspect Spark UI.
4. Compare task durations.
5. Review shuffle and spill metrics.
6. Check external system latency.
7. Inspect compute resource utilization.
8. Identify the applicable timeout configuration.

### Resolution

- Optimize the slow operation.
- Address data skew.
- Review external system calls.
- Adjust timeout configuration only when justified.
- Retry after addressing the underlying problem.

### Prevention

- Monitor task duration.
- Set appropriate timeout values.
- Monitor external dependencies.
- Review slow-running Spark stages.

---

## 12. Spark UI Investigation Checklist

During a compute-related failure, inspect:

| Spark UI Section | What to Investigate |
|---|---|
| Jobs | Failed and slow jobs |
| Stages | Stage execution time |
| Tasks | Task duration distribution |
| Executors | Memory and executor health |
| SQL/DataFrame | Query execution plans |
| Storage | Cached data |
| Environment | Spark configuration |

Important metrics:

- Executor memory usage.
- Executor CPU utilization.
- Shuffle read.
- Shuffle write.
- Memory spill.
- Disk spill.
- Task duration.
- Failed task count.

---

## 13. Information to Capture During an Incident

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| error_code | Compute-related error code |
| error_message | Complete error message |
| job_id | Databricks job identifier |
| run_id | Job execution identifier |
| cluster_id | Compute identifier, if available |
| task_name | Affected task |
| executor_id | Affected executor, if available |
| stage_id | Affected Spark stage, if available |
| duration_seconds | Execution duration |
| timestamp | Time of failure |
| resolution | Verified resolution, if known |

---

## 14. Related Runbooks

- pyspark.md
- orchestration.md
- storage.md
- integration.md

## 15. Important Notes

Not every slow Spark task indicates data skew.

Use Spark UI metrics, partition sizes, shuffle activity and task duration distribution to identify the actual bottleneck.

Do not increase compute resources without first understanding the resource bottleneck.
