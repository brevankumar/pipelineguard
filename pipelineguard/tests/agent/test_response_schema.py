
import pytest

from pipelineguard.agent.response_schema import (
    AgentResponse,
    SourceReference,
    create_error_response,
    create_insufficient_context_response,
    create_success_response,
)


def test_create_success_response():
    source = SourceReference(
        document_id="unity_catalog",
        source="unity_catalog.md",
        document_type="runbook",
        chunk_id="unity_catalog::chunk::0",
    )

    response = create_success_response(
        answer="Unity Catalog manages data access.",
        sources=[source],
        confidence=0.95,
    )

    assert response.status == "success"
    assert response.answer == "Unity Catalog manages data access."
    assert len(response.sources) == 1
    assert response.confidence == 0.95


def test_create_error_response():
    response = create_error_response(
        answer="Unable to process the request."
    )

    assert response.status == "error"
    assert response.sources == []
    assert response.confidence is None


def test_create_insufficient_context_response():
    response = create_insufficient_context_response(
        answer="The available knowledge is insufficient."
    )

    assert response.status == "insufficient_context"


def test_response_to_dict():
    response = create_success_response(
        answer="Delta Lake supports ACID transactions."
    )

    result = response.to_dict()

    assert result["status"] == "success"
    assert result["answer"] == (
        "Delta Lake supports ACID transactions."
    )
    assert result["sources"] == []


def test_response_from_dict():
    data = {
        "status": "success",
        "answer": "Unity Catalog manages permissions.",
        "sources": [
            {
                "document_id": "unity_catalog",
                "source": "unity_catalog.md",
                "document_type": "runbook",
                "chunk_id": "unity_catalog::chunk::0",
            }
        ],
        "confidence": 0.9,
        "metadata": {},
    }

    response = AgentResponse.from_dict(data)

    assert response.status == "success"
    assert isinstance(response.sources[0], SourceReference)
    assert response.sources[0].source == "unity_catalog.md"


def test_invalid_status():
    with pytest.raises(ValueError, match="Invalid response status"):
        AgentResponse(
            status="unknown",
            answer="Test",
        )


@pytest.mark.parametrize("confidence", [-0.1, 1.1, True, "high"])
def test_invalid_confidence(confidence):
    with pytest.raises(ValueError, match="Confidence"):
        AgentResponse(
            status="success",
            answer="Test",
            confidence=confidence,
        )


def test_invalid_sources():
    with pytest.raises(ValueError, match="Each source"):
        AgentResponse(
            status="success",
            answer="Test",
            sources=["invalid source"],
        )


def test_invalid_metadata():
    with pytest.raises(ValueError, match="Metadata"):
        AgentResponse(
            status="success",
            answer="Test",
            metadata="invalid",
        )


def test_from_dict_rejects_non_dictionary():
    with pytest.raises(ValueError, match="Response data"):
        AgentResponse.from_dict("invalid")


def test_from_dict_rejects_invalid_sources():
    with pytest.raises(ValueError, match="Sources must be a list"):
        AgentResponse.from_dict({
            "status": "success",
            "answer": "Test",
            "sources": "invalid",
        })
