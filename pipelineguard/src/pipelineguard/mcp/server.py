"""Streamable HTTP MCP server exposing approved PipelineGuard tools."""

from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from pipelineguard.agent.tool_handlers import create_pipelineguard_tool_registry
from pipelineguard.agent.tools import TOOL_DEFINITIONS, ToolRegistry
from pipelineguard.common.config import (
    MCP_ALLOWED_HOSTS,
    MCP_ALLOWED_ORIGINS,
)
from pipelineguard.mcp.authentication import BearerTokenMiddleware
from pipelineguard.mcp.authorization import authorize_tool


def create_mcp_server(
    tool_registry: ToolRegistry | None = None,
) -> MCPServer:
    """Create an MCP v2 server with only approved read-only tools."""
    registry = tool_registry or create_pipelineguard_tool_registry()
    server = MCPServer(
        name="pipelineguard",
        title="PipelineGuard",
        description=(
            "Read-only data platform troubleshooting, incident, job-run, "
            "and billing investigation tools."
        ),
        version="0.1.0",
    )

    def execute(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        authorize_tool(name)
        result = registry.execute(name, arguments)
        if not isinstance(result, dict):
            raise TypeError(f"MCP tool '{name}' returned a non-object result.")
        return result

    def search_knowledge_tool(
        query: str,
        top_k: int = 5,
    ) -> dict[str, Any]:
        return execute(
            "search_knowledge",
            {"query": query, "top_k": top_k},
        )

    def get_incidents_tool(
        status: str = "",
        limit: int = 20,
    ) -> dict[str, Any]:
        return execute(
            "get_incidents",
            {"status": status, "limit": limit},
        )

    def get_job_runs_tool(
        job_id: int,
        limit: int = 20,
    ) -> dict[str, Any]:
        return execute(
            "get_job_runs",
            {"job_id": job_id, "limit": limit},
        )

    def get_billing_summary_tool(
        start_date: str,
        end_date: str,
    ) -> dict[str, Any]:
        return execute(
            "get_billing_summary",
            {"start_date": start_date, "end_date": end_date},
        )

    server.tool(
        name="search_knowledge",
        description=TOOL_DEFINITIONS["search_knowledge"].description,
    )(search_knowledge_tool)
    server.tool(
        name="get_incidents",
        description=TOOL_DEFINITIONS["get_incidents"].description,
    )(get_incidents_tool)
    server.tool(
        name="get_job_runs",
        description=TOOL_DEFINITIONS["get_job_runs"].description,
    )(get_job_runs_tool)
    server.tool(
        name="get_billing_summary",
        description=TOOL_DEFINITIONS["get_billing_summary"].description,
    )(get_billing_summary_tool)
    return server


def create_mcp_http_app(
    tool_registry: ToolRegistry | None = None,
    bearer_token: str | None = None,
) -> Any:
    """Create the authenticated Streamable HTTP MCP ASGI application."""
    server = create_mcp_server(tool_registry=tool_registry)
    mcp_app = server.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(MCP_ALLOWED_HOSTS),
            allowed_origins=list(MCP_ALLOWED_ORIGINS),
        ),
    )
    mcp_app.add_middleware(
        BearerTokenMiddleware,
        expected_token=bearer_token,
    )
    return mcp_app