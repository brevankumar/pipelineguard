from unittest.mock import patch

import pytest

from pipelineguard.agent.tools import create_tool_registry
from pipelineguard.retrieval.rag_pipeline import ask_pipelineguard


def test_chat_investigates_job_id_and_returns_source_metadata():
    registry = create_tool_registry({
        "get_job_runs": lambda job_id, limit=20: {
            "source": "Databricks Jobs API",
            "job_id": str(job_id),
            "runs_observed": 2,
            "latest_run": {
                "job_id": str(job_id),
                "run_id": "run-9",
                "status": "SUCCESS",
                "start_time": "2026-01-02T00:00:00Z",
                "duration_seconds": 204,
            },
            "latest_run_tasks": [
                {
                    "run_id": "run-9",
                    "task_key": "bronze_ingestion",
                    "task_status": "SUCCESS",
                }
            ],
            "failed_runs": [
                {
                    "job_id": str(job_id),
                    "run_id": "run-8",
                    "status": "FAILED",
                    "error_message": "Workload failed",
                }
            ],
            "failed_tasks": [
                {
                    "job_id": str(job_id),
                    "run_id": "run-8",
                    "task_key": "bronze_ingestion",
                    "task_status": "FAILED",
                }
            ],
            "failed_task_diagnostics": [
                {
                    "run_id": "run-8",
                    "task_run_id": "task-run-8",
                    "task_key": "bronze_ingestion",
                    "output_status": "available",
                    "error_message": (
                        "[JVM_ATTRIBUTE_NOT_SUPPORTED] Directly accessing "
                        "the underlying Spark driver JVM using the attribute "
                        "'_jvm' is not supported on serverless compute."
                    ),
                    "stack_frames": ["ingestion.py:27 (load)"],
                }
            ],
            "previous_successful_run": {
                "job_id": str(job_id),
                "run_id": "run-7",
                "status": "SUCCESS",
                "start_time": "2026-01-01T00:00:00Z",
            },
            "evidence_note": "Only returned runs are summarized.",
        }
    })

    with patch(
        "pipelineguard.retrieval.rag_pipeline.search_knowledge",
        return_value=[
            {
                "source": "runbooks/schema.md",
                "document_id": "schema",
                "content": "Compare the input and target schemas.",
                "similarity_score": 0.8,
            }
        ],
    ):
        result = ask_pipelineguard(
            "Investigate Databricks job ID 42 and explain the latest run issues.",
            model=lambda **kwargs: pytest.fail(
                "Job status summaries must not depend on the LLM."
            ),
            tool_registry=registry,
        )

    assert result["tools_used"] == ["get_job_runs"]
    assert result["sources"] == [
        "runbooks/schema.md",
        "Databricks Jobs API",
    ]
    assert "run-9" in result["retrieval_details"][1]["content"]
    assert "Latest observed run: SUCCESS (run ID run-9)." in result["answer"]
    assert "Other failed runs in the returned history: 1." in result["answer"]
    assert "run-8 (FAILED)" in result["answer"]
    assert "bronze_ingestion" in result["answer"]
    assert "Failure diagnosis:" in result["answer"]
    assert "Confirmed cause" in result["answer"]
    assert "Spark driver JVM (`_jvm`)" in result["answer"]
    assert "Spark Connect-compatible API" in result["answer"]
    assert "[JVM_ATTRIBUTE_NOT_SUPPORTED]" not in result["answer"]
    assert "ingestion.py:27 (load)" not in result["answer"]
    assert "Stack locations:" not in result["answer"]
    assert "[JVM_ATTRIBUTE_NOT_SUPPORTED]" not in result["retrieval_details"][1]["content"]
    assert "Previous successful run: run-7" in result["answer"]
    assert result["model"] == "PipelineGuard live evidence summary"


def test_chat_marks_failed_live_lookup_as_unverified():
    registry = create_tool_registry({
        "get_job_runs": lambda job_id, limit=20: (_ for _ in ()).throw(
            RuntimeError("workspace unavailable")
        )
    })

    with patch(
        "pipelineguard.retrieval.rag_pipeline.search_knowledge",
        return_value=[],
    ):
        result = ask_pipelineguard(
            "Investigate job 42",
            model=lambda messages, tools: {
                "content": "The runbook recommends checking the job logs.",
                "tool_calls": [],
            },
            tool_registry=registry,
        )

    assert result["tool_failures"] == ["get_job_runs"]
    assert "could not be verified" in result["answer"]
    assert result["status"] == "unverified"


def test_chat_routes_job_run_issue_questions_to_live_incidents():
    registry = create_tool_registry({
        "get_incidents": lambda limit=20: {
            "source": "Databricks Jobs API",
            "runs_checked": 3,
            "incidents": [{"job_id": "42", "run_id": "run-9"}],
        }
    })
    received_messages = []

    def model(messages, tools):
        received_messages.extend(messages)
        return {
            "content": "One recent job-run issue was found.",
            "tool_calls": [],
        }

    with patch(
        "pipelineguard.retrieval.rag_pipeline.search_knowledge",
        return_value=[],
    ):
        result = ask_pipelineguard(
            "What issues are there in the latest Databricks job runs?",
            model=model,
            tool_registry=registry,
        )

    assert "LIVE OPERATIONAL EVIDENCE" in received_messages[1]["content"]
    assert result["tools_used"] == ["get_incidents"]
    assert "Databricks Jobs API" in result["sources"]


def test_chat_rejects_sensitive_input_before_retrieval():
    with (
        patch(
            "pipelineguard.retrieval.rag_pipeline.search_knowledge"
        ) as search,
        pytest.raises(ValueError, match="potentially sensitive credentials"),
    ):
        ask_pipelineguard(
            "Use Bearer abcdefghijklmnopqrstuvwxyz0123456789"
        )

    search.assert_not_called()
