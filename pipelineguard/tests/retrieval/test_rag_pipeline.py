from unittest.mock import patch

import pytest

from pipelineguard.agent.tools import create_tool_registry
from pipelineguard.retrieval.rag_pipeline import ask_pipelineguard


def test_chat_investigates_job_id_and_returns_source_metadata():
    registry = create_tool_registry({
        "get_job_runs": lambda job_id, limit=20: {
            "source": "Databricks Jobs API",
            "job_id": str(job_id),
            "latest_run": {
                "job_id": str(job_id),
                "run_id": "run-9",
                "status": "FAILED",
                "error_message": "Schema mismatch",
            },
        }
    })
    received_messages = []

    def model(messages, tools):
        received_messages.extend(messages)
        return {
            "content": "Job 42 failed in run run-9 due to the observed schema mismatch.",
            "tool_calls": [],
        }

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
            "Investigate job 42 failure",
            model=model,
            tool_registry=registry,
        )

    assert "LIVE OPERATIONAL EVIDENCE" in received_messages[1]["content"]
    assert result["tools_used"] == ["get_job_runs"]
    assert result["sources"] == [
        "runbooks/schema.md",
        "Databricks Jobs API",
    ]
    assert "run-9" in result["retrieval_details"][1]["content"]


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
    assert "could not be completed" in result["answer"]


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
