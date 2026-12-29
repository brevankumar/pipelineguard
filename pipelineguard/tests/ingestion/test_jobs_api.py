import json
import sys
from collections.abc import Iterable
from types import SimpleNamespace

import pytest

from pipelineguard.entrypoints import jobs_api_main
from pipelineguard.ingestion.jobs_api import fetch_job_runs


class FakeJobs:
    def __init__(self, runs: Iterable[object]) -> None:
        self.runs = runs
        self.kwargs: dict[str, object] | None = None

    def list_runs(
        self,
        *,
        job_id: int | None = None,
        expand_tasks: bool | None = None,
        start_time_from: int | None = None,
        start_time_to: int | None = None,
    ) -> Iterable[object]:
        self.kwargs = {
            "job_id": job_id,
            "expand_tasks": expand_tasks,
            "start_time_from": start_time_from,
            "start_time_to": start_time_to,
        }
        return self.runs


class FakeClient:
    def __init__(self, runs: list[object]) -> None:
        self.jobs = FakeJobs(runs)


def _run(run_id: int = 501, status: str = "FAILED") -> SimpleNamespace:
    state = SimpleNamespace(
        result_state=status,
        life_cycle_state="TERMINATED",
        state_message="A task failed.",
    )
    task = SimpleNamespace(
        run_id=601,
        task_key="transform",
        start_time=1_700_000_000_000,
        end_time=1_700_000_003_400,
        state=state,
    )
    return SimpleNamespace(
        run_id=run_id,
        job_id=42,
        run_name="daily-transform",
        start_time=1_700_000_000_000,
        end_time=1_700_000_010_250,
        attempt_number=1,
        state=state,
        tasks=[task],
    )


def _cli_records(**kwargs: object) -> dict[str, list[dict[str, str]]]:
    assert kwargs["max_runs"] == 1000
    return {"job_runs": [{"run_id": "501"}], "task_runs": []}


def test_fetch_job_runs_normalizes_run_and_task_records() -> None:
    client = FakeClient([_run()])

    result = fetch_job_runs(
        client,
        job_id=42,
        start_time_from=1_700_000_000_000,
        start_time_to=1_700_100_000_000,
        workspace_id="workspace-1",
        environment="dev",
    )

    assert result["job_runs"] == [
        {
            "workspace_id": "workspace-1",
            "job_id": "42",
            "run_id": "501",
            "job_name": "daily-transform",
            "environment": "dev",
            "source_platform": "DATABRICKS",
            "start_time": "2023-11-14T22:13:20.000Z",
            "end_time": "2023-11-14T22:13:30.250Z",
            "duration_seconds": 10,
            "status": "FAILED",
            "error_message": "A task failed.",
            "retry_count": 1,
            "source_system": "DATABRICKS_JOBS_API",
        }
    ]
    assert result["task_runs"][0] == {
        "workspace_id": "workspace-1",
        "job_id": "42",
        "run_id": "501",
        "task_run_id": "601",
        "task_key": "transform",
        "task_status": "FAILED",
        "start_time": "2023-11-14T22:13:20.000Z",
        "end_time": "2023-11-14T22:13:23.400Z",
        "duration_seconds": 3,
        "error_message": "A task failed.",
        "source_system": "DATABRICKS_JOBS_API",
    }
    assert client.jobs.kwargs == {
        "job_id": 42,
        "expand_tasks": True,
        "start_time_from": 1_700_000_000_000,
        "start_time_to": 1_700_100_000_000,
    }


def test_fetch_job_runs_caps_iterator_without_reading_an_extra_run() -> None:
    consumed: list[int] = []

    def runs() -> Iterable[object]:
        for run_id in (501, 502):
            consumed.append(run_id)
            yield _run(run_id)

    client = FakeClient(runs())

    result = fetch_job_runs(client, max_runs=1)

    assert [record["run_id"] for record in result["job_runs"]] == ["501"]
    assert consumed == [501]


def test_fetch_job_runs_leaves_active_run_duration_empty() -> None:
    run = _run(status="RUNNING")
    run.end_time = 0

    result = fetch_job_runs(FakeClient([run]))

    assert "duration_seconds" not in result["job_runs"][0]
    assert "end_time" not in result["job_runs"][0]
    assert "error_message" not in result["job_runs"][0]


def test_fetch_job_runs_reads_current_status_and_termination_details() -> None:
    run = _run()
    run.state = None
    run.status = SimpleNamespace(
        state="TERMINATED",
        termination_details=SimpleNamespace(
            code="RUN_EXECUTION_ERROR",
            type="CLIENT_ERROR",
            message="A task failed.",
        ),
    )
    run.tasks[0].state = None
    run.tasks[0].status = run.status

    result = fetch_job_runs(FakeClient([run]))

    assert result["job_runs"][0]["status"] == "FAILED"
    assert result["job_runs"][0]["error_code"] == "RUN_EXECUTION_ERROR"
    assert result["job_runs"][0]["error_category"] == "CLIENT_ERROR"
    assert result["job_runs"][0]["error_message"] == "A task failed."
    assert result["task_runs"][0]["task_status"] == "FAILED"
    assert result["task_runs"][0]["error_code"] == "RUN_EXECUTION_ERROR"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"job_id": 0}, "job_id"),
        ({"start_time_from": 10, "start_time_to": 9}, "start_time_from"),
        ({"max_runs": 0}, "max_runs"),
    ],
)
def test_fetch_job_runs_rejects_invalid_filters(
    kwargs: dict[str, int],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        fetch_job_runs(FakeClient([]), **kwargs)


def test_fetch_job_runs_rejects_runs_without_required_ids() -> None:
    run = SimpleNamespace(run_id=None, job_id=42)

    with pytest.raises(ValueError, match="run ID"):
        fetch_job_runs(FakeClient([run]))


def test_jobs_api_cli_omits_empty_task_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    output_dir = tmp_path / "live"
    monkeypatch.setattr(
        sys,
        "argv",
        ["jobs_api_main", "--output-dir", str(output_dir)],
    )
    monkeypatch.setattr(
        jobs_api_main,
        "fetch_job_runs",
        _cli_records,
    )

    jobs_api_main.main()

    assert json.loads((output_dir / "job_runs.json").read_text(encoding="utf-8")) == [
        {"run_id": "501"}
    ]
    assert not (output_dir / "task_runs.json").exists()


def test_jobs_api_cli_rejects_stale_task_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    output_dir = tmp_path / "live"
    output_dir.mkdir()
    (output_dir / "task_runs.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        ["jobs_api_main", "--output-dir", str(output_dir)],
    )
    monkeypatch.setattr(
        jobs_api_main,
        "fetch_job_runs",
        _cli_records,
    )

    with pytest.raises(FileExistsError, match="stale task data"):
        jobs_api_main.main()

    assert not (output_dir / "job_runs.json").exists()
