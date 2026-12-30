from pipelineguard.detection.rca import (
    build_job_run_investigation,
    diagnose_task_failure,
)


def test_investigation_keeps_task_evidence_with_its_run():
    job_runs = [
        {
            "job_id": "42",
            "run_id": "1002",
            "status": "FAILED",
            "start_time": "2026-01-02T00:00:00.000Z",
            "error_code": "INTERNAL_ERROR",
        },
        {
            "job_id": "42",
            "run_id": "1001",
            "status": "SUCCESS",
            "start_time": "2026-01-01T00:00:00.000Z",
        },
    ]
    task_runs = [
        {
            "job_id": "42",
            "run_id": "1002",
            "task_run_id": "2002",
            "task_status": "FAILED",
            "error_message": "Executor failed",
        },
        {
            "job_id": "42",
            "run_id": "1001",
            "task_run_id": "2001",
            "task_status": "SUCCESS",
        },
    ]

    result = build_job_run_investigation(job_runs, task_runs)

    assert result["latest_run"]["run_id"] == "1002"
    assert result["failed_runs"][0]["error_code"] == "INTERNAL_ERROR"
    assert [task["task_run_id"] for task in result["latest_run_tasks"]] == ["2002"]
    assert [task["task_run_id"] for task in result["failed_tasks"]] == ["2002"]
    assert result["previous_successful_run"]["run_id"] == "1001"


def test_investigation_reports_empty_history_without_inventing_runs():
    result = build_job_run_investigation([], [])

    assert result["runs_observed"] == 0
    assert result["failed_runs"] == []
    assert result["previous_successful_run"] is None


def test_diagnosis_explains_serverless_jvm_failure_with_actionable_fix():
    diagnosis = diagnose_task_failure({
        "output_status": "available",
        "error_message": (
            "[JVM_ATTRIBUTE_NOT_SUPPORTED] Directly accessing the Spark "
            "driver JVM using '_jvm' is not supported on serverless compute."
        ),
    })

    assert diagnosis["certainty"] == "confirmed"
    assert "Spark driver JVM" in diagnosis["cause"]
    assert "Spark Connect-compatible API" in diagnosis["recommendation"]
    assert "Dedicated access mode" in diagnosis["recommendation"]


def test_diagnosis_does_not_guess_from_framework_stack_frames():
    diagnosis = diagnose_task_failure({
        "output_status": "available",
        "error_message": (
            "at org.apache.spark.sql.connect.execution."
            "ExecuteThreadRunner.run(ExecuteThreadRunner.scala:661)"
        ),
        "stack_frames": [
            "ExecuteThreadRunner.scala:661 (run)",
        ],
    })

    assert diagnosis["certainty"] == "unknown"
    assert "does not identify an application-level cause" in diagnosis["cause"]
    assert "first application-level error" in diagnosis["recommendation"]
