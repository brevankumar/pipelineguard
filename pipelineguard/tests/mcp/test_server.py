import asyncio

from fastapi.testclient import TestClient

from pipelineguard.api.main import create_app
from pipelineguard.mcp.authentication import verify_bearer_token
from pipelineguard.mcp.server import create_mcp_server


def test_mcp_server_registers_only_approved_tools():
    server = create_mcp_server()

    tools = asyncio.run(server.list_tools())

    assert {tool.name for tool in tools} == {
        "search_knowledge",
        "get_incidents",
        "get_job_runs",
        "get_billing_summary",
    }


def test_bearer_token_validation():
    token = "pipelineguard-test-token-" + "x" * 24

    assert verify_bearer_token(f"Bearer {token}", token)
    assert not verify_bearer_token(f"Bearer {token}", "wrong")
    assert not verify_bearer_token(f"Bearer {token}", "short")
    assert not verify_bearer_token(token, token)


def test_mcp_http_requires_bearer_token(monkeypatch):
    token = "pipelineguard-test-token-" + "x" * 24
    monkeypatch.setenv("MCP_BEARER_TOKEN", token)

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        denied = client.post("/mcp/", json={})
        assert denied.status_code == 401

        initialized = client.post(
            "/mcp/",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "test-client", "version": "1.0"},
                },
            },
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json, text/event-stream",
            },
        )
        tools = client.post(
            "/mcp/",
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list",
                "params": {},
            },
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json, text/event-stream",
            },
        )

    assert initialized.status_code == 200
    assert '"protocolVersion":"2025-03-26"' in initialized.text
    assert tools.status_code == 200
    assert all(
        name in tools.text
        for name in (
            "search_knowledge",
            "get_job_runs",
            "get_incidents",
            "get_billing_summary",
        )
    )


def test_mcp_http_is_unavailable_without_a_configured_token(monkeypatch):
    monkeypatch.delenv("MCP_BEARER_TOKEN", raising=False)

    with TestClient(create_app(), base_url="http://localhost:8000") as client:
        response = client.post("/mcp/", json={})

    assert response.status_code == 503
