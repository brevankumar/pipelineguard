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
    registry = create_pipelineguard_tool_registry(workspace_client=client)

    result = registry.execute(
        "get_job_runs",
        {"job_id": 42, "limit": 10},
    )

    assert result["latest_run"]["run_id"] == "1002"
    assert result["failed_tasks"][0]["run_id"] == "1002"
    assert result["previous_successful_run"]["run_id"] == "1001"
    mock_fetch.assert_called_once_with(
        client=client,
        job_id=42,
        max_runs=10,
    )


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
