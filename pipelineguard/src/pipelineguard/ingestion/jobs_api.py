from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from itertools import islice
from typing import Any, Protocol


class JobsService(Protocol):
    def list_runs(
        self,
        *,
        job_id: int | None = None,
        expand_tasks: bool | None = None,
        start_time_from: int | None = None,
        start_time_to: int | None = None,
    ) -> Iterable[object]: ...


class WorkspaceJobsClient(Protocol):
    jobs: JobsService


def _create_workspace_client() -> WorkspaceJobsClient:
    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise RuntimeError(
            "Databricks Jobs ingestion requires the databricks extra. "
            "Install it with `pip install -e '.[databricks]'`."
        ) from exc

    return WorkspaceClient()


def _field(value: object, name: str) -> object | None:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _required_id(value: object | None, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Databricks response has an invalid {field_name}.")
    return value


def _timestamp(value: object | None, field_name: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Databricks response has an invalid {field_name} timestamp.")
    # Jobs API uses epoch zero when the timestamp has not been set.
    if value == 0:
        return None

    return (
        datetime.fromtimestamp(value / 1000, tz=UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def _duration_seconds(start_time: object | None, end_time: object | None) -> int | None:
    if start_time is None or end_time is None:
        return None
    if (
        isinstance(start_time, bool)
        or not isinstance(start_time, int)
        or isinstance(end_time, bool)
        or not isinstance(end_time, int)
    ):
        raise ValueError("Databricks response has invalid run timestamps.")
    if start_time == 0 or end_time == 0:
        return None
    if end_time < start_time:
        raise ValueError("Databricks response has an end time before its start time.")

    return (end_time - start_time) // 1000


def _enum_text(value: object | None) -> str | None:
    if value is None:
        return None
    value = getattr(value, "value", value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Databricks response has an invalid status value.")
    return value.upper()


def _record_state(record: object) -> object | None:
    state = _field(record, "state")
    return state if state is not None else _field(record, "status")


def _status(state: object | None) -> str:
    result_state = _field(state, "result_state")
    if result_state is None:
        termination_details = _field(state, "termination_details")
        termination_code = _enum_text(_field(termination_details, "code"))
        if termination_code is not None:
            if termination_code in {
                "SUCCESS",
                "SUCCESS_WITH_FAILURES",
                "SKIPPED",
                "DISABLED",
            }:
                return termination_code
            if termination_code in {"CANCELED", "USER_CANCELED"}:
                return "CANCELED"
            if termination_code == "MAX_CONCURRENT_RUNS_EXCEEDED":
                return "MAXIMUM_CONCURRENT_RUNS_REACHED"
            return "FAILED"
        result_state = _field(state, "life_cycle_state")
        if result_state is None:
            result_state = _field(state, "state")
    if result_state is None:
        return "UNKNOWN"

    return _enum_text(result_state) or "UNKNOWN"


def _error_code(state: object | None, status: str) -> str | None:
    if status in {"SUCCESS", "SUCCESS_WITH_FAILURES"}:
        return None
    termination_details = _field(state, "termination_details")
    return _enum_text(_field(termination_details, "code"))


def _error_category(state: object | None, status: str) -> str | None:
    if status in {"SUCCESS", "SUCCESS_WITH_FAILURES"}:
        return None
    termination_details = _field(state, "termination_details")
    return _enum_text(_field(termination_details, "type"))


def _error_message(state: object | None, status: str) -> str | None:
    if status in {
        "SUCCESS",
        "RUNNING",
        "PENDING",
        "QUEUED",
        "WAITING",
        "WAITING_FOR_RETRY",
        "TERMINATING",
        "BLOCKED",
    }:
        return None
    message = _field(state, "state_message")
    if not isinstance(message, str) or not message:
        termination_details = _field(state, "termination_details")
        message = _field(termination_details, "message")
    return message if isinstance(message, str) and message else None


def _normalize_task(
    task: object,
    job_id: int,
    parent_run_id: int,
    workspace_id: str | None,
) -> dict[str, Any]:
    task_run_id = _required_id(_field(task, "run_id"), "task run ID")
    task_key = _field(task, "task_key")
    if not isinstance(task_key, str) or not task_key.strip():
        raise ValueError("Databricks response has an invalid task key.")

    state = _record_state(task)
    status = _status(state)
    start_time = _field(task, "start_time")
    end_time = _field(task, "end_time")

    record = {
        "workspace_id": workspace_id,
        "job_id": str(job_id),
        "run_id": str(parent_run_id),
        "task_run_id": str(task_run_id),
        "task_key": task_key,
        "task_status": status,
        "start_time": _timestamp(start_time, "task start"),
        "end_time": _timestamp(end_time, "task end"),
        "duration_seconds": _duration_seconds(start_time, end_time),
        "error_code": _error_code(state, status),
        "error_message": _error_message(state, status),
        "source_system": "DATABRICKS_JOBS_API",
    }
    return {key: value for key, value in record.items() if value is not None}


def _normalize_run(
    run: object,
    workspace_id: str | None,
    environment: str | None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run_id = _required_id(_field(run, "run_id"), "run ID")
    job_id = _required_id(_field(run, "job_id"), "job ID")
    start_time = _field(run, "start_time")
    end_time = _field(run, "end_time")
    state = _record_state(run)
    status = _status(state)
    run_name = _field(run, "run_name")
    if run_name is not None and not isinstance(run_name, str):
        raise ValueError("Databricks response has an invalid run name.")
    attempt_number = _field(run, "attempt_number")
    if attempt_number is None:
        retry_count = 0
    elif (
        isinstance(attempt_number, bool)
        or not isinstance(attempt_number, int)
        or attempt_number < 0
    ):
        raise ValueError("Databricks response has an invalid attempt number.")
    else:
        retry_count = attempt_number

    job_record = {
        "workspace_id": workspace_id,
        "job_id": str(job_id),
        "run_id": str(run_id),
        "job_name": run_name,
        "environment": environment,
        "pipeline_layer": None,
        "source_platform": "DATABRICKS",
        "start_time": _timestamp(start_time, "job start"),
        "end_time": _timestamp(end_time, "job end"),
        "duration_seconds": _duration_seconds(start_time, end_time),
        "status": status,
        "error_code": _error_code(state, status),
        "error_category": _error_category(state, status),
        "error_message": _error_message(state, status),
        "retry_count": retry_count,
        "records_processed": None,
        "source_system": "DATABRICKS_JOBS_API",
        "is_slow_scenario": None,
    }

    raw_tasks = _field(run, "tasks")
    if raw_tasks is None:
        task_records = []
    elif isinstance(raw_tasks, (list, tuple)):
        task_records = [_normalize_task(task, job_id, run_id, workspace_id) for task in raw_tasks]
    else:
        raise ValueError("Databricks response has an invalid task list.")

    return (
        {key: value for key, value in job_record.items() if value is not None},
        task_records,
    )


def fetch_job_runs(
    client: WorkspaceJobsClient | None = None,
    *,
    job_id: int | None = None,
    start_time_from: int | None = None,
    start_time_to: int | None = None,
    workspace_id: str | None = None,
    environment: str | None = None,
    max_runs: int | None = 1000,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch and normalize Databricks job and task run records.

    Databricks timestamps are milliseconds since the Unix epoch. The SDK
    iterator handles API pagination; max_runs optionally caps collected runs.
    """
    if job_id is not None and (
        isinstance(job_id, bool) or not isinstance(job_id, int) or job_id <= 0
    ):
        raise ValueError("job_id must be a positive integer.")
    for field_name, value in (
        ("start_time_from", start_time_from),
        ("start_time_to", start_time_to),
    ):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value < 0
        ):
            raise ValueError(f"{field_name} must be a non-negative integer.")
    if (
        start_time_from is not None
        and start_time_to is not None
        and start_time_from > start_time_to
    ):
        raise ValueError("start_time_from cannot be later than start_time_to.")
    for field_name, value in (("workspace_id", workspace_id), ("environment", environment)):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{field_name} must be a non-empty string.")
    if max_runs is not None and (
        isinstance(max_runs, bool) or not isinstance(max_runs, int) or max_runs <= 0
    ):
        raise ValueError("max_runs must be a positive integer or None.")

    workspace_client = client if client is not None else _create_workspace_client()
    job_records = []
    task_records = []
    runs = workspace_client.jobs.list_runs(
        job_id=job_id,
        expand_tasks=True,
        start_time_from=start_time_from,
        start_time_to=start_time_to,
    )
    if max_runs is not None:
        runs = islice(runs, max_runs)
    for run in runs:
        job_record, run_tasks = _normalize_run(
            run=run,
            workspace_id=workspace_id,
            environment=environment,
        )
        job_records.append(job_record)
        task_records.extend(run_tasks)

    return {
        "job_runs": job_records,
        "task_runs": task_records,
    }
