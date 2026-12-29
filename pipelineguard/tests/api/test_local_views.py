from fastapi.testclient import TestClient

from pipelineguard.api.main import create_app


def test_knowledge_base_lists_indexed_sources(monkeypatch):
    monkeypatch.setattr(
        "pipelineguard.api.main.list_document_summaries",
        lambda: [
            {
                "document_id": "delta_runbook",
                "source": "delta.md",
                "document_type": "runbook",
                "chunk_count": 3,
                "expected_chunks": 3,
            }
        ],
    )

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.get("/api/v1/knowledge-base")

    assert response.status_code == 200
    assert response.json()["total_documents"] == 1
    assert response.json()["total_chunks"] == 3


def test_monitoring_returns_local_gold_summary(monkeypatch):
    monkeypatch.setattr(
        "pipelineguard.api.main.get_monitoring_snapshot",
        lambda: {
            "data_source": "Local Gold Delta snapshot",
            "summary": {
                "jobs": 1,
                "total_runs": 4,
                "failed_runs": 1,
                "successful_runs": 3,
            },
            "jobs": [],
            "billing_usage": [],
        },
    )

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.get("/api/v1/monitoring")

    assert response.status_code == 200
    assert response.json()["summary"]["failed_runs"] == 1
    assert response.json()["data_source"] == "Local Gold Delta snapshot"


def test_incidents_reports_local_aggregate_only(monkeypatch):
    monkeypatch.setattr(
        "pipelineguard.api.main.get_incident_snapshot",
        lambda: {
            "data_source": "Local Gold Delta aggregates",
            "total_incidents": 2,
            "alerts_by_severity": [{"severity": "HIGH", "count": 2}],
            "details_available": False,
        },
    )

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.get("/api/v1/incidents")

    assert response.status_code == 200
    assert response.json()["total_incidents"] == 2
    assert response.json()["details_available"] is False
