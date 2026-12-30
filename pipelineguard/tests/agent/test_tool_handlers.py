from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from pipelineguard.agent.tool_handlers import (
    create_pipelineguard_tool_registry,
)


@patch("pipelineguard.agent.tool_handlers.fetch_job_runs")
def test_job_run_handler_returns_evidence_and_history_comparison(mock_fetch):
    mock_fetch.return_value = {
        "job_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "status": "FAILED",
                "start_time": "2026-01-02T00:00:00.000Z",
                "error_message": "Schema changed",
            },
            {
                "job_id": "42",
                "run_id": "1001",
                "status": "SUCCESS",
                "start_time": "2026-01-01T00:00:00.000Z",
            },
        ],
        "task_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "task_run_id": "2002",
                "task_status": "FAILED",
                "task_key": "load",
            }
        ],
    }
    client = Mock()
    client.jobs.get_run_output.return_value = SimpleNamespace(
        error="Workload failed.",
        error_trace=(
            'Traceback (most recent call last):\n'
            '  File "/Workspace/Users/alice/transform.py", line 27, '
            "in transform\n"
            '    raise ValueError("invalid source column")\n'
            "ValueError: invalid source column"
        ),
    )
    registry = create_pipelineguard_tool_registry(workspace_client=client)

    result = registry.execute(
        "get_job_runs",
        {"job_id": 42, "limit": 10},
    )

    assert result["latest_run"]["run_id"] == "1002"
    assert result["failed_tasks"][0]["run_id"] == "1002"
    assert result["previous_successful_run"]["run_id"] == "1001"
    assert result["failed_task_diagnostics"] == [
        {
            "run_id": "1002",
            "task_run_id": "2002",
            "task_key": "load",
            "error_message": "Workload failed.",
            "exception": "ValueError: invalid source column",
            "stack_frames": ["transform.py:27 (transform)"],
            "output_status": "available",
        }
    ]
    mock_fetch.assert_called_once_with(
        client=client,
        job_id=42,
        max_runs=10,
    )
    client.jobs.get_run_output.assert_called_once_with(run_id=2002)


@patch("pipelineguard.agent.tool_handlers.fetch_job_runs")
def test_job_run_handler_surfaces_output_permission_failure(mock_fetch):
    mock_fetch.return_value = {
        "job_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "status": "FAILED",
                "start_time": "2026-01-02T00:00:00.000Z",
            }
        ],
        "task_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "task_run_id": "2002",
                "task_status": "FAILED",
                "task_key": "load",
            }
        ],
    }
    client = Mock()
    client.jobs.get_run_output.side_effect = PermissionError("denied")
    registry = create_pipelineguard_tool_registry(workspace_client=client)

    result = registry.execute("get_job_runs", {"job_id": 42})

    assert result["failed_task_diagnostics"] == [
        {
            "run_id": "1002",
            "task_run_id": "2002",
            "task_key": "load",
            "output_status": "unavailable",
            "retrieval_error": "PermissionError",
        }
    ]


@patch("pipelineguard.agent.tool_handlers.fetch_job_runs")
def test_job_run_handler_extracts_exception_from_logs_without_returning_logs(
    mock_fetch,
):
    mock_fetch.return_value = {
        "job_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "status": "FAILED",
                "start_time": "2026-01-02T00:00:00.000Z",
            }
        ],
        "task_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "task_run_id": "2002",
                "task_status": "FAILED",
                "task_key": "load",
            }
        ],
    }
    client = Mock()
    client.jobs.get_run_output.return_value = SimpleNamespace(
        error="Workload failed.",
        error_trace=None,
        logs=(
            'Traceback (most recent call last):\n'
            '  File "/Workspace/Users/alice/transform.py", line 27, '
            "in transform\n"
            '    raise ValueError("invalid source column")\n'
            "ValueError: invalid source column"
        ),
    )
    registry = create_pipelineguard_tool_registry(workspace_client=client)

    result = registry.execute("get_job_runs", {"job_id": 42})

    diagnostic = result["failed_task_diagnostics"][0]
    assert diagnostic["exception"] == "ValueError: invalid source column"
    assert diagnostic["stack_frames"] == ["transform.py:27 (transform)"]
    assert "logs" not in diagnostic
    assert "raise ValueError" not in str(diagnostic)


@patch("pipelineguard.agent.tool_handlers.fetch_job_runs")
def test_job_run_handler_caps_failed_task_output_requests(mock_fetch):
    mock_fetch.return_value = {
        "job_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "status": "FAILED",
                "start_time": "2026-01-02T00:00:00.000Z",
            }
        ],
        "task_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "task_run_id": str(task_run_id),
                "task_status": "FAILED",
                "task_key": f"task_{task_run_id}",
            }
            for task_run_id in range(2000, 2011)
        ],
    }
    client = Mock()
    client.jobs.get_run_output.return_value = SimpleNamespace(
        error="[JVM_ATTRIBUTE_NOT_SUPPORTED] " + "x" * 4000,
        error_trace=None,
    )
    registry = create_pipelineguard_tool_registry(workspace_client=client)

    result = registry.execute("get_job_runs", {"job_id": 42})

    assert len(result["failed_task_diagnostics"]) == 10
    assert result["diagnostic_tasks_omitted"] == 1
    assert client.jobs.get_run_output.call_count == 10
    first_error = result["failed_task_diagnostics"][0]["error_message"]
    assert first_error.startswith("[JVM_ATTRIBUTE_NOT_SUPPORTED]")
    assert "[Remaining diagnostic text truncated.]" in first_error
    assert len(first_error) <= 3000


@patch("pipelineguard.agent.tool_handlers.fetch_job_runs")
def test_incidents_are_explicitly_limited_to_live_job_history(mock_fetch):
    mock_fetch.return_value = {
        "job_runs": [
            {
                "job_id": "42",
                "run_id": "1002",
                "status": "FAILED",
                "error_message": "Permission denied",
            }
        ],
        "task_runs": [],
    }
    registry = create_pipelineguard_tool_registry(workspace_client=Mock())

    result = registry.execute(
        "get_incidents",
        {"status": "OPEN", "limit": 5},
    )

    assert result["coverage"] == "recent job and task failures only"
    assert result["incidents"][0]["run_id"] == "1002"
    assert result["incidents"][0]["message"] == "Permission denied"


def test_knowledge_tool_surfaces_provider_failure_without_fallback():
    def failing_search(query, top_k):
        raise RuntimeError("index unavailable")

    registry = create_pipelineguard_tool_registry(
        workspace_client=Mock(),
        knowledge_search=failing_search,
    )

    with pytest.raises(RuntimeError, match="Knowledge search failed"):
        registry.execute(
            "search_knowledge",
            {"query": "Delta Lake"},
        )
