"""Evidence-preserving summaries for live Databricks job history."""

import re
from datetime import datetime
from typing import Any

FAILED_STATUSES = {
    "FAILED",
    "TIMEDOUT",
    "INTERNAL_ERROR",
    "CANCELED",
    "SUCCESS_WITH_FAILURES",
}


def diagnose_task_failure(
    diagnostic: dict[str, Any],
) -> dict[str, str]:
    """Turn task output into a concise, evidence-qualified diagnosis."""
    error = diagnostic.get("error_message")
    exception = diagnostic.get("exception")
    evidence = " ".join(
        value for value in (error, exception)
        if isinstance(value, str)
    )
    normalized = evidence.upper()
    output_status = diagnostic.get("output_status")

    if output_status == "unavailable":
        return {
            "category": "output_unavailable",
            "certainty": "unknown",
            "cause": "Task output could not be retrieved, so the failure cause is unverified.",
            "recommendation": (
                "Confirm the API identity can read task-run output, then "
                "retry the investigation."
            ),
        }

    if "JVM_ATTRIBUTE_NOT_SUPPORTED" in normalized or (
        "_JVM" in normalized
        and "SERVERLESS" in normalized
        and "NOT SUPPORTED" in normalized
    ):
        return {
            "category": "serverless_jvm_access",
            "certainty": "confirmed",
            "cause": (
                "The task accesses the Spark driver JVM (`_jvm`), which "
                "Databricks Serverless does not support."
            ),
            "recommendation": (
                "Replace direct JVM access with a Spark Connect-compatible "
                "API. If JVM access is required, use compute configured "
                "with Dedicated access mode instead of Serverless."
            ),
        }

    if re.search(
        r"\b(?:invalid|unresolved|missing|unknown)\s+"
        r"(?:source\s+)?column\b|UNRESOLVED_COLUMN|CANNOT RESOLVE",
        normalized,
    ):
        return {
            "category": "invalid_column_reference",
            "certainty": "likely",
            "cause": (
                "The task reports a column reference that does not match "
                "its input data."
            ),
            "recommendation": (
                "Compare the configured column mapping with the current "
                "input schema and check for upstream column renames."
            ),
        }

    if "MODULENOTFOUNDERROR" in normalized or "NO MODULE NAMED" in normalized:
        return {
            "category": "missing_dependency",
            "certainty": "likely",
            "cause": "A Python dependency required by the task is unavailable.",
            "recommendation": (
                "Add the dependency to the task's configured environment "
                "and ensure that environment is attached to the task."
            ),
        }

    if any(
        marker in normalized
        for marker in ("PERMISSION_DENIED", "ACCESS_DENIED", "PERMISSIONERROR")
    ):
        return {
            "category": "permission_denied",
            "certainty": "likely",
            "cause": (
                "The identity running the task appears to lack access to "
                "a required resource."
            ),
            "recommendation": (
                "Check the job's run-as identity and its required resource "
                "permissions."
            ),
        }

    if any(
        marker in normalized
        for marker in ("FILENOTFOUNDERROR", "PATH_NOT_FOUND")
    ):
        return {
            "category": "missing_path",
            "certainty": "likely",
            "cause": (
                "The task refers to a file or path that could not be found."
            ),
            "recommendation": (
                "Verify the configured path exists and is accessible to the "
                "job's run-as identity."
            ),
        }

    if (
        output_status == "no_diagnostic_details"
        or not evidence
        or evidence.strip().lower() in {"workload failed", "task failed"}
    ):
        cause = (
            "Databricks returned only a generic failure or framework stack "
            "frames, not the originating task error."
        )
    else:
        exception_type = (
            exception.split(":", 1)[0].rsplit(".", 1)[-1]
            if isinstance(exception, str) and exception
            else None
        )
        cause = (
            f"The task raised {exception_type}, but the returned evidence "
            "does not establish its underlying cause."
            if exception_type
            else (
                "The returned task output does not identify an "
                "application-level cause."
            )
        )

    return {
        "category": "insufficient_error_evidence",
        "certainty": "unknown",
        "cause": cause,
        "recommendation": (
            "Inspect the first application-level error in the Databricks "
            "task output; for pipeline tasks, check the pipeline update "
            "event log."
        ),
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