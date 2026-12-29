"""Read-only views over the local Gold Delta snapshot."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_LOCAL_GOLD_PATH = Path(
    os.getenv(
        "PIPELINEGUARD_GOLD_PATH",
        str(_PROJECT_ROOT / "data" / "lakehouse" / "gold"),
    )
)
_ALLOWED_TABLES = {"job_runs", "billing_usage", "alerts", "incident_history"}


@lru_cache(maxsize=1)
def _spark_session() -> Any:
    from pipelineguard.lakehouse.runtime import create_spark_session

    return create_spark_session("PipelineGuard-UI")


def _read_gold_table(table_name: str) -> list[dict[str, Any]]:
    if table_name not in _ALLOWED_TABLES:
        raise ValueError(f"Unsupported local Gold table: {table_name}")

    table_path = _LOCAL_GOLD_PATH / table_name
    if not (table_path / "_delta_log").is_dir():
        raise FileNotFoundError(
            f"Local Gold Delta table is unavailable: {table_name}"
        )

    rows = (
        _spark_session()
        .read.format("delta")
        .load(str(table_path))
        .limit(200)
        .collect()
    )
    return [row.asDict(recursive=True) for row in rows]


def get_monitoring_snapshot() -> dict[str, Any]:
    jobs = _read_gold_table("job_runs")
    billing_usage = _read_gold_table("billing_usage")
    total_runs = sum(int(job.get("total_runs") or 0) for job in jobs)
    failed_runs = sum(int(job.get("failed_runs") or 0) for job in jobs)
    successful_runs = sum(
        int(job.get("successful_runs") or 0) for job in jobs
    )

    return {
        "data_source": "Local Gold Delta snapshot",
        "summary": {
            "jobs": len(jobs),
            "total_runs": total_runs,
            "failed_runs": failed_runs,
            "successful_runs": successful_runs,
        },
        "jobs": jobs,
        "billing_usage": billing_usage,
    }


def get_incident_snapshot() -> dict[str, Any]:
    history = _read_gold_table("incident_history")
    alerts = _read_gold_table("alerts")

    return {
        "data_source": "Local Gold Delta aggregates",
        "total_incidents": sum(
            int(row.get("total_incidents") or 0) for row in history
        ),
        "alerts_by_severity": alerts,
        "details_available": False,
    }
