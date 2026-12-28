# Databricks Orchestration Troubleshooting Runbook

## 1. Purpose

This runbook describes common orchestration and workflow failures in Databricks.

Databricks Jobs and Workflows coordinate multiple tasks, notebooks, Python scripts, SQL queries, pipelines, and other workloads.

PipelineGuard uses this knowledge to help users troubleshoot job execution and scheduling problems.

## 2. Databricks Jobs and Workflows Overview

A Databricks Job is used to automate and schedule data processing tasks.

A workflow can contain multiple tasks connected through dependencies.

Important orchestration concepts:

| Component | Responsibility |
|---|---|
| Job | Defines the overall workflow |
| Task | Represents an individual unit of work |
| Task dependency | Defines execution order between tasks |
| Schedule | Defines when a job should execute |
| Job parameters | Passes configuration values to tasks |
| Retry policy | Controls retry attempts after failures |
| Timeout | Limits execution duration |
| Job run | Represents one execution of a job |
| Task run | Represents one task execution within a job run |
| Notifications | Sends alerts about job execution status |

Example workflow:

```text
Source Ingestion
       |
       v
Data Validation
       |
       v
Data Transformation
       |
       v
Gold Table Creation
       |
       v
Data Quality Checks
```

Each task can have its own execution status, logs, parameters, and retry configuration.

## 3. Common Orchestration Failures

### 3.1 JOB_FAILURE

**Description**

A Databricks job fails because one or more required tasks do not complete successfully.

**Common causes**

- Notebook execution error.
- Python exception.
- SQL execution failure.
- Missing input data.
- Incorrect job parameters.
- Insufficient permissions.
- Compute startup failure.
- External service unavailable.
- Upstream task failure.

**Troubleshooting**

1. Open the Databricks Jobs and Workflows page.
2. Locate the failed job run.
3. Identify the failed task.
4. Open the task output and error logs.
5. Identify the actual exception.
6. Check whether the failure originated from an upstream task.
7. Verify job parameters and input paths.
8. Check compute availability and permissions.
9. Correct the underlying issue.
10. Rerun the failed workflow when appropriate.

Do not assume that the overall job failure identifies the original failing component. Inspect the individual task status.

### 3.2 TASK_FAILURE

**Description**

An individual task in a Databricks workflow fails during execution.

**Common causes**

- Python or PySpark exception.
- Invalid SQL statement.
- Missing table or column.
- Schema mismatch.
- Missing permissions.
- Invalid input parameters.
- External API failure.
- Data quality validation failure.

**Troubleshooting**

1. Identify the failed task.
2. Review the task execution output.
3. Inspect the exception and stack trace.
4. Verify input parameters.
5. Check source table availability.
6. Validate the expected schema.
7. Verify the required Unity Catalog permissions.
8. Check whether an upstream task completed successfully.
9. Correct the issue and rerun the task or workflow.

### 3.3 UPSTREAM_TASK_FAILURE

**Description**

A task cannot execute successfully because one of its required upstream tasks failed.

Example:

```text
Ingestion Task
      |
      v
Transformation Task
      |
      v
Validation Task
```

If the ingestion task fails, the transformation task may be skipped or marked as dependent on a failed task.

**Common causes**

- Upstream job failure.
- Missing dependency output.
- Incorrect task dependency configuration.
- Upstream task timeout.
- Upstream task not completed.

**Troubleshooting**

1. Identify the affected downstream task.
2. Review its configured dependencies.
3. Find the earliest failed upstream task.
4. Inspect the upstream task logs.
5. Resolve the upstream failure.
6. Verify that the required output is available.
7. Rerun the workflow.

Do not troubleshoot only the downstream task when its required upstream dependency has failed.

### 3.4 TASK_TIMEOUT

**Description**

A task exceeds its configured execution timeout.

**Common causes**

- Large data volume.
- Slow SQL query.
- Inefficient Spark transformations.
- Data skew.
- External API delays.
- Database connection delays.
- Insufficient compute resources.

**Troubleshooting**

1. Check the task's configured timeout.
2. Compare actual execution duration with historical runs.
3. Review Spark UI when the task runs Spark workloads.
4. Inspect SQL execution time for SQL tasks.
5. Check external API response times.
6. Review input data volume.
7. Identify slow stages or operations.
8. Optimize the workload where appropriate.
9. Adjust the timeout only when the longer execution is expected and acceptable.

Increasing the timeout does not fix an inefficient workload or an unavailable dependency.

### 3.5 JOB_SCHEDULE_FAILURE

**Description**

A scheduled job does not start at its expected execution time.

**Common causes**

- Job is paused.
- Incorrect schedule configuration.
- Incorrect timezone.
- Schedule expression error.
- Job configuration changed.
- Compute or platform availability issue.
- Concurrent execution restrictions.

**Troubleshooting**

1. Verify that the job is enabled.
2. Review its schedule configuration.
3. Confirm the configured timezone.
4. Check the expected next run time.
5. Review job run history.
6. Check whether an earlier run is still active.
7. Inspect job notifications and platform errors.
8. Confirm that the job has not been manually paused.

### 3.6 MAX_CONCURRENT_RUNS_REACHED

**Description**

A new job run cannot start because the configured maximum number of concurrent runs has been reached.

**Common causes**

- Previous job runs are still executing.
- Job execution takes longer than expected.
- Multiple triggers start the same job.
- Maximum concurrent runs is configured too low.

**Troubleshooting**

1. Review active job runs.
2. Check the execution duration of each run.
3. Identify overlapping schedules or triggers.
4. Verify the maximum concurrent runs setting.
5. Check whether previous runs are stuck or delayed.
6. Adjust concurrency only after evaluating resource availability and data-processing correctness.

Avoid allowing overlapping runs when they can cause duplicate writes or conflicting data updates.

### 3.7 RETRY_EXHAUSTED

**Description**

A task continues to fail after using all configured retry attempts.

**Common causes**

- Persistent application error.
- Incorrect credentials.
- Missing permissions.
- Invalid input data.
- External dependency unavailable.
- Incorrect retry configuration.

**Troubleshooting**

1. Check the configured retry count.
2. Review logs from each attempt.
3. Determine whether the error is transient or permanent.
4. Fix the underlying issue.
5. Verify whether the operation is safe to execute again.
6. Review retry intervals and backoff settings.
7. Rerun the task after correcting the problem.

Retries are useful for temporary failures. They do not resolve persistent configuration or application errors.

### 3.8 JOB_PARAMETER_ERROR

**Description**

A job fails because required parameters are missing or contain invalid values.

**Common causes**

- Missing job parameter.
- Incorrect parameter name.
- Invalid parameter type.
- Incorrect default value.
- Incorrect parameter mapping between tasks.
- Unexpected empty input.

**Troubleshooting**

1. Review the job parameter configuration.
2. Check the task-level parameter mapping.
3. Verify required parameter names.
4. Validate the parameter values.
5. Confirm that the notebook or script reads the correct parameter.
6. Check whether the job uses the expected default values.

### 3.9 TASK_DEPENDENCY_CONFIGURATION_ERROR

**Description**

A workflow task does not execute as expected because its dependency configuration is incorrect.

**Common causes**

- Missing dependency.
- Incorrect upstream task reference.
- Circular dependency.
- Incorrect run-if condition.
- Incorrect task execution order.

**Troubleshooting**

1. Review the workflow task graph.
2. Verify the dependency references.
3. Check the configured run-if condition.
4. Confirm that the intended upstream tasks exist.
5. Verify the execution order.
6. Remove invalid or unnecessary dependencies.
7. Test the workflow after correcting the configuration.

### 3.10 JOB_CLUSTER_OR_COMPUTE_FAILURE

**Description**

A job cannot start or execute because its associated compute resources are unavailable or fail during startup.

**Common causes**

- Compute configuration error.
- Insufficient resource availability.
- Invalid runtime configuration.
- Startup failure.
- Policy restrictions.
- Access or permission problems.

**Troubleshooting**

1. Review the job compute configuration.
2. Check the cluster or serverless execution status.
3. Inspect startup error messages.
4. Verify the runtime and library configuration.
5. Check applicable compute policies.
6. Review resource availability.
7. Confirm the required permissions.

For detailed compute troubleshooting, refer to `compute.md`.

## 4. Understanding Job and Task Status

Common execution statuses include:

| Status | Meaning |
|---|---|
| PENDING | Run is waiting to start |
| RUNNING | Job or task is executing |
| SUCCESS | Execution completed successfully |
| FAILED | Execution failed |
| SKIPPED | Task was not executed |
| TIMEDOUT | Execution exceeded its timeout |
| CANCELED | Execution was canceled |
| BLOCKED | Execution is waiting on a dependency or condition |

Exact status names and available states can vary by Databricks interface and API.

## 5. Retry and Failure Handling Best Practices

### Retry transient failures

Retries can help with:

- Temporary network failures.
- Temporary service unavailability.
- Transient compute interruptions.
- Temporary API rate limits.

### Avoid retrying permanent failures

Examples include:

- Invalid SQL syntax.
- Missing columns.
- Incorrect credentials.
- Permission denied.
- Invalid job parameters.
- Invalid configuration.

### Use bounded retries

Configure:

- Maximum retry attempts.
- Retry intervals.
- Exponential backoff where supported.
- Appropriate task timeouts.

### Make tasks safe to rerun

A task should ideally be idempotent.

Idempotency means that executing the same operation more than once does not produce unintended duplicate or inconsistent results.

For example, use appropriate Delta Lake `MERGE` logic or controlled overwrite patterns instead of blindly appending the same data during every retry.

## 6. General Orchestration Troubleshooting Checklist

- [ ] Correct job identified.
- [ ] Failed job run identified.
- [ ] Failed task identified.
- [ ] Upstream dependencies checked.
- [ ] Task logs reviewed.
- [ ] Job parameters verified.
- [ ] Schedule and timezone checked.
- [ ] Retry configuration reviewed.
- [ ] Timeout configuration reviewed.
- [ ] Concurrent run limits checked.
- [ ] Compute availability verified.
- [ ] Required permissions checked.
- [ ] Output data availability verified.
- [ ] Rerun safety confirmed.

## 7. Incident Information to Capture

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| job_id | Databricks job identifier |
| run_id | Job run identifier |
| task_key | Failed task identifier |
| task_run_id | Individual task run identifier |
| error_type | Job failure, task failure, timeout, or other error |
| error_message | Sanitized error message |
| start_time | Execution start time |
| end_time | Execution end time |
| duration | Total execution duration |
| retry_count | Number of retry attempts |
| upstream_task | Relevant upstream task |
| compute_type | Job compute or serverless |
| resolution_status | Current incident status |
| resolution | Action taken to resolve the issue |

## 8. Security and Operational Considerations

- Do not store credentials in job parameters.
- Use approved secret-management mechanisms.
- Restrict job permissions according to operational requirements.
- Avoid exposing sensitive data in task logs.
- Verify idempotency before enabling automatic retries.
- Monitor repeated failures and long-running tasks.
- Avoid unnecessary overlapping job executions.

## 9. Related Runbooks

- `compute.md` — Compute and Spark execution failures.
- `access.md` — Authentication and authorization problems.
- `delta.md` — Delta Lake transaction and data-write failures.
- `integration.md` — External service and API failures.
- `storage.md` — Storage access and connectivity problems.
- `streaming.md` — Streaming workload failures.