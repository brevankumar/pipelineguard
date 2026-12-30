"""Read-only operational handlers used by chat and the MCP server."""

import re
from collections.abc import Mapping
from datetime import date
from typing import Any

from pipelineguard.agent.guardrails import redact_sensitive_data
from pipelineguard.agent.tools import (
    ToolExecutionError,
    ToolRegistry,
    create_tool_registry,
)
from pipelineguard.common.config import DATABRICKS_WAREHOUSE_ID
from pipelineguard.detection.rca import FAILED_STATUSES, build_job_run_investigation
from pipelineguard.ingestion.billing import fetch_billing_usage
from pipelineguard.ingestion.jobs_api import fetch_job_runs
from pipelineguard.retrieval.knowledge_search import search_knowledge

MAX_FAILED_TASK_DIAGNOSTICS = 10
MAX_DIAGNOSTIC_TEXT_LENGTH = 3000
MAX_STACK_FRAMES = 8


def _create_workspace_client() -> Any:
    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise ToolExecutionError(
            "Databricks tools require the optional databricks dependencies."
        ) from exc
    return WorkspaceClient()


def _positive_limit(limit: int) -> int:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100.")
    return limit


def _redact_output(value: Any) -> Any:
    if isinstance(value, str):
        return redact_sensitive_data(value)
    if isinstance(value, list):
        return [_redact_output(item) for item in value]
    if isinstance(value, dict):
        return {
            key: _redact_output(item)
            for key, item in value.items()
        }
    return value


def _output_field(output: object, name: str) -> object | None:
    if isinstance(output, Mapping):
        return output.get(name)
    return getattr(output, name, None)


def _bounded_redacted_text(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = redact_sensitive_data(value.strip())
    if len(text) > MAX_DIAGNOSTIC_TEXT_LENGTH:
        marker = "\n[Remaining diagnostic text truncated.]"
        return (
            text[:MAX_DIAGNOSTIC_TEXT_LENGTH - len(marker)]
            + marker
        )
    return text


def _trace_diagnostics(error_trace: object) -> dict[str, Any]:
    if not isinstance(error_trace, str) or not error_trace.strip():
        return {}

    frames = []
    exception = None
    for line in error_trace.splitlines():
        text = line.strip()
        if text.startswith('File "') and ", line " in text:
            location = text.split('File "', 1)[1].split('"', 1)[0]
            filename = location.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
            line_number = re.search(r", line (\d+)", text)
            function = re.search(r", in ([^,]+)", text)
            frame = filename
            if line_number is not None:
                frame += f":{line_number.group(1)}"
            if function is not None:
                frame += f" ({function.group(1)})"
            frames.append(frame)
        elif text.startswith("at "):
            frames.append(text[:500])
        if len(frames) > MAX_STACK_FRAMES:
            del frames[:-MAX_STACK_FRAMES]

        if re.match(
            r"^(?:Caused by:\s*)?(?:[A-Za-z_$][\w.$]*"
            r"(?:Error|Exception|Failure|Interrupt|Exit)|Exception)"
            r"(?::|\b)",
            text,
        ):
            exception = _bounded_redacted_text(text)

    result: dict[str, Any] = {}
    if exception is not None:
        result["exception"] = exception
    if frames:
        result["stack_frames"] = [
            _bounded_redacted_text(frame) or frame
            for frame in frames[-MAX_STACK_FRAMES:]
        ]
    return result


def _failed_task_diagnostics(
    workspace_client: Any,
    failed_tasks: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    unique_tasks = []
    seen_task_run_ids = set()
    for task in failed_tasks:
        task_run_id = task.get("task_run_id")
        if not isinstance(task_run_id, str) or task_run_id in seen_task_run_ids:
            continue
        seen_task_run_ids.add(task_run_id)
        unique_tasks.append(task)

    diagnostics = []
    for task in unique_tasks[:MAX_FAILED_TASK_DIAGNOSTICS]:
        task_run_id = task["task_run_id"]
        diagnostic: dict[str, Any] = {
            "run_id": task.get("run_id"),
            "task_run_id": task_run_id,
            "task_key": task.get("task_key"),
        }
        try:
            output = workspace_client.jobs.get_run_output(
                run_id=int(task_run_id),
            )
        except (OSError, TimeoutError, ValueError) as exc:
            diagnostic.update({
                "output_status": "unavailable",
                "retrieval_error": type(exc).__name__,
            })
        else:
            error_message = _bounded_redacted_text(
                _output_field(output, "error")
            )
            error_details = _trace_diagnostics(
                _output_field(output, "error")
            )
            trace_details = _trace_diagnostics(
                _output_field(output, "error_trace")
            )
            log_details = _trace_diagnostics(
                _output_field(output, "logs")
            )
            diagnostic.update(error_details)
            diagnostic.update(log_details)
            diagnostic.update(trace_details)
            stack_frames = list(dict.fromkeys(
                log_details.get("stack_frames", [])
                + trace_details.get("stack_frames", [])
            ))
            if stack_frames:
                diagnostic["stack_frames"] = stack_frames[-MAX_STACK_FRAMES:]
            if error_message is not None:
                diagnostic["error_message"] = error_message
            diagnostic["output_status"] = (
                "available"
                if (
                    error_message
                    or diagnostic.get("exception")
                    or diagnostic.get("stack_frames")
                )
                else "no_diagnostic_details"
            )
        diagnostics.append(_redact_output(diagnostic))

    omitted = max(0, len(unique_tasks) - len(diagnostics))
    return diagnostics, omitted


def _incident_records(
    job_runs: list[dict[str, Any]],
    task_runs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    incidents: list[dict[str, Any]] = []
    for run in job_runs:
        status = run.get("status")
        if not isinstance(status, str) or status.upper() not in FAILED_STATUSES:
            continue
        incidents.append({
            "incident_id": f"job:{run.get('job_id')}:{run.get('run_id')}",
            "incident_type": "JOB_FAILURE",
            "incident_status": "OPEN",
            "job_id": run.get("job_id"),
            "run_id": run.get("run_id"),
            "message": run.get("error_message") or run.get("error_code"),
            "source": "Databricks Jobs API",
        })

    failed_run_ids = {
        run.get("run_id")
        for run in job_runs
        if isinstance(run.get("status"), str)
        and run["status"].upper() in FAILED_STATUSES
    }
    for task in task_runs:
        status = task.get("task_status")
        if (
            task.get("run_id") not in failed_run_ids
            or not isinstance(status, str)
            or status.upper() not in FAILED_STATUSES
        ):
            continue
        incidents.append({
            "incident_id": (
                f"task:{task.get('job_id')}:{task.get('task_run_id')}"
            ),
            "incident_type": "TASK_FAILURE",
            "incident_status": "OPEN",
            "job_id": task.get("job_id"),
            "run_id": task.get("run_id"),
            "task_run_id": task.get("task_run_id"),
            "task_key": task.get("task_key"),
            "message": task.get("error_message") or task.get("error_code"),
            "source": "Databricks Jobs API",
        })
    return incidents


def create_pipelineguard_tool_registry(
    *,
    workspace_client: Any = None,
    knowledge_search: Any = search_knowledge,
) -> ToolRegistry:
    """Create the approved tool registry with lazy, read-only data access."""
    client = workspace_client

    def get_client() -> Any:
        nonlocal client
        if client is None:
            client = _create_workspace_client()
        return client

    def search_handler(query: str, top_k: int = 5) -> dict[str, Any]:
        try:
            results = knowledge_search(query=query, top_k=top_k)
        except Exception as exc:
            raise ToolExecutionError(
                "Knowledge search failed; no retrieved evidence is available."
            ) from exc
        return {
            "source": "PipelineGuard knowledge base",
            "results": results,
        }

    def job_runs_handler(job_id: int, limit: int = 20) -> dict[str, Any]:
        if isinstance(job_id, bool) or not isinstance(job_id, int) or job_id <= 0:
            raise ValueError("job_id must be a positive integer.")
        limit = _positive_limit(limit)
        try:
            runs = fetch_job_runs(
                client=get_client(),
                job_id=job_id,
                max_runs=limit,
            )
        except Exception as exc:
            raise ToolExecutionError(
                "Databricks Jobs API lookup failed; job history could not be verified."
            ) from exc
        investigation = build_job_run_investigation(
            job_runs=runs["job_runs"],
            task_runs=runs["task_runs"],
        )
        diagnostics, omitted = _failed_task_diagnostics(
            workspace_client=get_client(),
            failed_tasks=investigation["failed_tasks"],
        )
        investigation["failed_task_diagnostics"] = diagnostics
        investigation["diagnostic_tasks_omitted"] = omitted
        return _redact_output(investigation)

    def incidents_handler(
        status: str = "",
        limit: int = 20,
    ) -> dict[str, Any]:
        limit = _positive_limit(limit)
        normalized_status = status.strip().upper()
        if normalized_status and normalized_status not in {
            "OPEN",
            "ACKNOWLEDGED",
            "CLOSED",
        }:
            raise ValueError(
                "status must be OPEN, ACKNOWLEDGED, or CLOSED."
            )
        try:
            runs = fetch_job_runs(
                client=get_client(),
                max_runs=limit,
            )
        except Exception as exc:
            raise ToolExecutionError(
                "Databricks Jobs API lookup failed; incidents could not be verified."
            ) from exc
        incidents = _incident_records(
            job_runs=runs["job_runs"],
            task_runs=runs["task_runs"],
        )
        if normalized_status and normalized_status != "OPEN":
            incidents = []
        return {
            "source": "Databricks Jobs API",
            "coverage": "recent job and task failures only",
            "runs_checked": len(runs["job_runs"]),
            "run_limit": limit,
            "incidents": _redact_output(incidents[:limit]),
        }

    def billing_handler(
        start_date: str,
        end_date: str,
    ) -> dict[str, Any]:
        if not all(
            isinstance(value, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
            for value in (start_date, end_date)
        ):
            raise ValueError("Dates must use YYYY-MM-DD format.")
        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except (TypeError, ValueError) as exc:
            raise ValueError("Dates must use YYYY-MM-DD format.") from exc
        if start >= end:
            raise ValueError("start_date must be earlier than end_date.")
        if not DATABRICKS_WAREHOUSE_ID:
            raise ToolExecutionError(
                "DATABRICKS_WAREHOUSE_ID is not configured; billing cannot be queried."
            )
        try:
            records = fetch_billing_usage(
                warehouse_id=DATABRICKS_WAREHOUSE_ID,
                start_date=start,
                end_date=end,
                client=get_client(),
            )
        except Exception as exc:
            raise ToolExecutionError(
                "Databricks billing query failed; cost usage could not be verified."
            ) from exc

        totals: dict[str, dict[str, float | int | bool]] = {}
        for record in records:
            currency = record.get("currency") or "UNKNOWN"
            group = totals.setdefault(
                currency,
                {
                    "usage_records": 0,
                    "estimated_cost": 0.0,
                    "complete": True,
                },
            )
            group["usage_records"] = int(group["usage_records"]) + 1
            estimate = record.get("estimated_cost")
            if isinstance(estimate, (int, float)) and not isinstance(estimate, bool):
                group["estimated_cost"] = float(group["estimated_cost"]) + estimate
            else:
                group["complete"] = False

        summaries = [
            {
                "currency": currency,
                "usage_records": values["usage_records"],
                "estimated_cost": (
                    values["estimated_cost"]
                    if values["complete"]
                    else None
                ),
                "cost_estimate_complete": values["complete"],
            }
            for currency, values in sorted(totals.items())
        ]
        return _redact_output({
            "source": "Databricks system.billing usage and list_prices",
            "start_date_inclusive": start.isoformat(),
            "end_date_exclusive": end.isoformat(),
            "records_returned": len(records),
            "costs_by_currency": summaries,
            "cost_note": (
                "Costs are list-price estimates and are not invoice totals."
            ),
        })

    return create_tool_registry({
        "search_knowledge": search_handler,
        "get_incidents": incidents_handler,
        "get_job_runs": job_runs_handler,
        "get_billing_summary": billing_handler,
    })
