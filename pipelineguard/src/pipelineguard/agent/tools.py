
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

# =========================================================
# TOOL DEFINITION
# =========================================================

@dataclass(frozen=True)
class ToolDefinition:
    """Defines an approved AI assistant tool."""

    name: str
    description: str
    parameters: dict[str, Any]


# =========================================================
# APPROVED TOOL DEFINITIONS
# =========================================================

TOOL_DEFINITIONS = {
    "search_knowledge": ToolDefinition(
        name="search_knowledge",
        description=(
            "Search PipelineGuard runbooks and technical documentation."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Technical question or search query.",
                },
                "top_k": {
                    "type": "integer",
                    "description": "Maximum number of results.",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    ),

    "get_incidents": ToolDefinition(
        name="get_incidents",
        description=(
            "Retrieve recent failed Databricks job and task incidents from "
            "live Jobs API run history. The result is limited to job history."
        ),
        parameters={
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "description": "Optional incident status filter.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of incidents.",
                },
            },
            "required": [],
            "additionalProperties": False,
        },
    ),

    "get_job_runs": ToolDefinition(
        name="get_job_runs",
        description=(
            "Investigate recent Databricks job runs and associated task "
            "failures, including the previous successful run and bounded "
            "failed-task error and stack details when available."
        ),
        parameters={
            "type": "object",
            "properties": {
                "job_id": {
                    "type": "integer",
                    "description": "Positive Databricks job identifier.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of job runs.",
                },
            },
            "required": ["job_id"],
            "additionalProperties": False,
        },
    ),

    "get_billing_summary": ToolDefinition(
        name="get_billing_summary",
        description="Retrieve PipelineGuard billing information.",
        parameters={
            "type": "object",
            "properties": {
                "start_date": {
                    "type": "string",
                    "description": "Start date in YYYY-MM-DD format.",
                },
                "end_date": {
                    "type": "string",
                    "description": "End date in YYYY-MM-DD format.",
                },
            },
            "required": ["start_date", "end_date"],
            "additionalProperties": False,
        },
    ),
}


# =========================================================
# TOOL REGISTRY
# =========================================================

class ToolExecutionError(RuntimeError):
    """A safe, user-facing failure from an approved operational tool."""


class ToolRegistry:
    """
    Registers and executes approved PipelineGuard tools.

    Tool handlers are injected as Python callables.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[..., Any]] = {}

    # -----------------------------------------------------
    # Registration
    # -----------------------------------------------------

    def register(
        self,
        name: str,
        handler: Callable[..., Any],
    ) -> None:
        """Register a handler for an approved tool."""

        if name not in TOOL_DEFINITIONS:
            raise ValueError(
                f"Tool '{name}' is not approved."
            )

        if not callable(handler):
            raise ValueError(
                "Tool handler must be callable."
            )

        if name in self._handlers:
            raise ValueError(
                f"Tool '{name}' is already registered."
            )

        self._handlers[name] = handler

    # -----------------------------------------------------
    # Tool Schema Generation
    # -----------------------------------------------------

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """
        Return registered tools in OpenAI-compatible
        function-calling format.
        """

        definitions = []

        for name in self._handlers:

            tool = TOOL_DEFINITIONS[name]

            definitions.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": deepcopy(tool.parameters),
                },
            })

        return definitions

    # -----------------------------------------------------
    # Argument Validation
    # -----------------------------------------------------

    @staticmethod
    def _validate_arguments(
        definition: ToolDefinition,
        arguments: dict[str, Any],
    ) -> None:
        """Validate tool arguments against the approved schema."""

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a dictionary."
            )

        properties = definition.parameters["properties"]
        required = definition.parameters["required"]

        # Validate required arguments.
        missing = [
            key for key in required
            if key not in arguments
        ]

        if missing:
            raise ValueError(
                f"Missing required arguments: {', '.join(missing)}"
            )

        # Reject unexpected arguments.
        unexpected = set(arguments) - set(properties)

        if unexpected:
            raise ValueError(
                f"Unexpected arguments: {', '.join(sorted(unexpected))}"
            )

        # Validate argument types.
        for key, value in arguments.items():

            expected_type = properties[key]["type"]

            if expected_type == "string":
                valid = isinstance(value, str)

            elif expected_type == "integer":
                valid = (
                    isinstance(value, int)
                    and not isinstance(value, bool)
                )

            else:
                valid = False

            if not valid:
                raise ValueError(
                    f"Argument '{key}' must be of type "
                    f"{expected_type}."
                )

    # -----------------------------------------------------
    # Tool Execution
    # -----------------------------------------------------

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """Validate arguments and execute a registered tool."""

        if name not in TOOL_DEFINITIONS:
            raise ValueError(
                f"Unknown tool: {name}"
            )

        if name not in self._handlers:
            raise ValueError(
                f"Tool '{name}' has no registered handler."
            )

        definition = TOOL_DEFINITIONS[name]

        self._validate_arguments(
            definition=definition,
            arguments=arguments,
        )

        handler = self._handlers[name]

        return handler(**arguments)


# =========================================================
# REGISTRY FACTORY
# =========================================================

def create_tool_registry(
    handlers: dict[str, Callable[..., Any]],
) -> ToolRegistry:
    """
    Create a registry using supplied approved handlers.

    Example:
        registry = create_tool_registry({
            "search_knowledge": my_search_function,
        })
    """

    if not isinstance(handlers, dict):
        raise ValueError(
            "Handlers must be a dictionary."
        )

    registry = ToolRegistry()

    for name, handler in handlers.items():
        registry.register(
            name=name,
            handler=handler,
        )

    return registry
