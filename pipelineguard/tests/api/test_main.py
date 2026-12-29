from fastapi.testclient import TestClient

from pipelineguard.api.main import create_app
from pipelineguard.retrieval.rag_pipeline import PipelineGuardServiceError


def test_chat_exposes_tool_evidence_metadata(monkeypatch):
    monkeypatch.setattr(
        "pipelineguard.api.main.ask_pipelineguard",
        lambda **kwargs: {
            "question": kwargs["question"],
            "answer": "Job 42 failed in run 1002.",
            "sources": ["Databricks Jobs API"],
            "model": "test-model",
            "retrieved_chunks": 0,
            "retrieval_details": [],
            "status": "success",
            "tools_used": ["get_job_runs"],
            "tool_failures": [],
        },
    )

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.post(
            "/api/v1/chat",
            json={"question": "Investigate job 42"},
        )

    assert response.status_code == 200
    assert response.json()["tools_used"] == ["get_job_runs"]
    assert response.json()["sources"] == ["Databricks Jobs API"]


def test_chat_surfaces_service_configuration_failure(monkeypatch):
    def fail(**kwargs):
        raise PipelineGuardServiceError("Databricks index is unavailable.")

    monkeypatch.setattr("pipelineguard.api.main.ask_pipelineguard", fail)

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.post(
            "/api/v1/chat",
            json={"question": "Explain Delta Lake"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "Databricks index is unavailable."
