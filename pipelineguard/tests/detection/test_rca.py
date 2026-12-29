from pipelineguard.detection.rca import build_job_run_investigation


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
