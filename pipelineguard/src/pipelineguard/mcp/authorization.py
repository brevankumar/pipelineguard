"""Allowlist authorization for read-only PipelineGuard MCP tools."""

from pipelineguard.agent.tools import TOOL_DEFINITIONS

ALLOWED_MCP_TOOLS = frozenset(TOOL_DEFINITIONS)


def authorize_tool(tool_name: str) -> None:
    """Reject tools that are not in PipelineGuard's approved read-only set."""
    if tool_name not in ALLOWED_MCP_TOOLS:
        raise PermissionError(
            f"MCP tool '{tool_name}' is not authorized."
        )