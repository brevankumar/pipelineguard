"""Evidence-preserving summaries for live Databricks job history."""

from datetime import datetime
from typing import Any

FAILED_STATUSES = {
    "FAILED",
    "TIMEDOUT",
    "INTERNAL_ERROR",
    "CANCELED",
    "SUCCESS_WITH_FAILURES",
}


def _timestamp_key(record: dict[str, Any]) -> str:
    value = record.get("start_time")
    if not isinstance(value, str):
        return ""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return ""
    return parsed.isoformat()


def _status(record: dict[str, Any]) -> str:
    value = record.get("status")
    return value.upper() if isinstance(value, str) else "UNKNOWN"


def build_job_run_investigation(
    job_runs: list[dict[str, Any]],
    task_runs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Summarize run history without mixing fields from different runs."""
    if not isinstance(job_runs, list) or not all(
        isinstance(run, dict) for run in job_runs
    ):
        raise ValueError("job_runs must be a list of records.")
    if not isinstance(task_runs, list) or not all(
        isinstance(task, dict) for task in task_runs
    ):
        raise ValueError("task_runs must be a list of records.")

    ordered_runs = sorted(
        job_runs,
        key=_timestamp_key,
        reverse=True,
    )
    if not ordered_runs:
        return {
            "source": "Databricks Jobs API",
            "runs_observed": 0,
            "message": "No job runs were returned for this job.",
            "failed_runs": [],
            "failed_tasks": [],
            "previous_successful_run": None,
        }

    latest_run = ordered_runs[0]
    latest_run_id = latest_run.get("run_id")
    latest_run_tasks = [
        task for task in task_runs
        if task.get("run_id") == latest_run_id
    ]
    failed_runs = [
        run for run in ordered_runs
        if _status(run) in FAILED_STATUSES
    ]
    failed_run_ids = {
        run.get("run_id")
        for run in failed_runs
    }
    failed_tasks = [
        task for task in task_runs
        if task.get("run_id") in failed_run_ids
        and _status({"status": task.get("task_status")}) in FAILED_STATUSES
    ]

    latest_time = _timestamp_key(latest_run)
    previous_successful_run = next(
        (
            run for run in ordered_runs[1:]
            if _status(run) == "SUCCESS"
            and _timestamp_key(run) < latest_time
        ),
        None,
    )

    return {
        "source": "Databricks Jobs API",
        "job_id": latest_run.get("job_id"),
        "runs_observed": len(ordered_runs),
        "latest_run": latest_run,
        "latest_run_tasks": latest_run_tasks,
        "failed_runs": failed_runs,
        "failed_tasks": failed_tasks,
        "previous_successful_run": previous_successful_run,
        "evidence_note": (
            "This summary covers only the runs returned by the Jobs API "
            "request; it is not a complete job history unless the requested "
            "window and result limit cover it."
        ),
    }