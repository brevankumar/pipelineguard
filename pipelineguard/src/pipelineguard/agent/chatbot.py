
"""PipelineGuard AI chatbot orchestration."""

import json
import re
from collections.abc import Callable
from typing import Any

from pipelineguard.agent.guardrails import (
    detect_prompt_injection,
    detect_sensitive_data,
    validate_assistant_output,
    validate_user_input,
)
from pipelineguard.agent.prompts import (
    SYSTEM_PROMPT,
    build_user_prompt,
)
from pipelineguard.agent.response_schema import AgentResponse
from pipelineguard.agent.tools import ToolExecutionError

# =========================================================
# RESPONSE HANDLING
# =========================================================

def _create_response(
    status: str,
    answer: str,
    metadata: dict[str, Any] | None = None,
) -> AgentResponse:
    """Create a standardized chatbot response."""

    return AgentResponse(
        status=status,
        answer=answer,
        metadata=metadata if metadata is not None else {},
    )


# =========================================================
# MODEL RESPONSE VALIDATION
# =========================================================

def _validate_model_response(
    response: Any,
) -> dict[str, Any]:
    """Validate the response returned by an LLM adapter."""

    if not isinstance(response, dict):
        raise ValueError(
            "Model response must be a dictionary."
        )

    content = response.get("content")
    tool_calls = response.get("tool_calls", [])

    if content is not None and not isinstance(content, str):
        raise ValueError(
            "Model response content must be a string."
        )

    if not isinstance(tool_calls, list):
        raise ValueError(
            "Model tool_calls must be a list."
        )

    for tool_call in tool_calls:
        if not isinstance(tool_call, dict):
            raise ValueError(
                "Each tool call must be a dictionary."
            )

        name = tool_call.get("name")
        arguments = tool_call.get("arguments")

        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Each tool call must contain a valid name."
            )

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool call arguments must be a dictionary."
            )

    return {
        "content": content,
        "tool_calls": tool_calls,
    }


# =========================================================
# TOOL CALL PREPARATION
# =========================================================

def _prepare_tool_calls(
    tool_calls: list[dict[str, Any]],
    round_number: int,
) -> list[dict[str, Any]]:
    """
    Assign a unique ID to every tool call.

    The same ID is used in the corresponding tool response.
    """

    prepared_calls = []

    for index, tool_call in enumerate(tool_calls):
        prepared_call = dict(tool_call)

        prepared_call["id"] = (
            tool_call.get("id")
            or f"round_{round_number}_tool_{index}"
        )

        prepared_calls.append(prepared_call)

    return prepared_calls


# =========================================================
# TOOL EXECUTION
# =========================================================

def _execute_tool(
    tool_registry: Any,
    tool_call: dict[str, Any],
) -> dict[str, Any]:
    """Execute an approved tool and normalize its result."""

    try:
        result = tool_registry.execute(
            name=tool_call["name"],
            arguments=tool_call["arguments"],
        )

        return {
            "status": "success",
            "result": result,
        }

    except (ToolExecutionError, ValueError, RuntimeError, TimeoutError, OSError):
        return {
            "status": "error",
            "message": (
                "The requested tool failed. Its operational result "
                "could not be verified."
            ),
        }


def _append_tool_results(
    messages: list[dict[str, Any]],
    tool_calls: list[dict[str, Any]],
    tool_registry: Any,
) -> list[str]:
    """Execute tool calls and append their results to the conversation."""

    failures = []
    for tool_call in tool_calls:
        tool_result = _execute_tool(
            tool_registry=tool_registry,
            tool_call=tool_call,
        )

        messages.append({
            "role": "tool",
            "name": tool_call["name"],
            "tool_call_id": tool_call["id"],
            "content": json.dumps(
                tool_result,
                default=str,
            ),
        })
        if tool_result["status"] == "error":
            failures.append(tool_call["name"])
    return failures


# =========================================================
# CHATBOT INPUT VALIDATION
# =========================================================

def _validate_chatbot_configuration(
    model: Callable[..., dict[str, Any]],
    max_tool_rounds: int,
) -> str | None:
    """Validate the chatbot model and tool-round configuration."""

    if not callable(model):
        return "The model must be a callable function."

    if (
        isinstance(max_tool_rounds, bool)
        or not isinstance(max_tool_rounds, int)
        or max_tool_rounds < 0
    ):
        return "max_tool_rounds must be a non-negative integer."

    return None


def _validate_query(query: str) -> tuple[str | None, str | None]:
    """Validate user input and apply input security checks."""

    try:
        validated_query = validate_user_input(query)

        if isinstance(validated_query, str):
            query = validated_query

    except (TypeError, ValueError) as exc:
        return None, str(exc)

    if detect_prompt_injection(query):
        return (
            None,
            "The request was rejected by the input security checks.",
        )

    if detect_sensitive_data(query):
        return (
            None,
            "The request contains potentially sensitive information.",
        )

    return query, None


# =========================================================
# TOOL DEFINITION LOADING
# =========================================================

def _load_tool_definitions(
    tool_registry: Any,
) -> tuple[list[dict[str, Any]] | None, str | None]:
    """Load approved tool definitions from the registry."""

    try:
        tool_definitions = tool_registry.get_tool_definitions()

        if not isinstance(tool_definitions, list):
            raise ValueError(
                "Tool definitions must be a list."
            )

        return tool_definitions, None

    except Exception:
        return (
            None,
            "Unable to load approved tool definitions.",
        )


# =========================================================
# FINAL RESPONSE VALIDATION
# =========================================================

def _validate_final_response(
    content: str,
    tool_rounds: int,
) -> AgentResponse:
    """Validate and create the final assistant response."""

    if not content.strip():
        return _create_response(
            "insufficient_context",
            "The assistant did not return an answer.",
        )

    content = _deduplicate_repeated_paragraphs(content)

    try:
        validated_output = validate_assistant_output(content)

        if isinstance(validated_output, str):
            content = validated_output

    except (TypeError, ValueError):
        return _create_response(
            "error",
            "The assistant response failed output validation.",
        )

    return _create_response(
        "success",
        content,
        metadata={
            "tool_rounds": tool_rounds,
        },
    )


def _deduplicate_repeated_paragraphs(content: str) -> str:
    """Remove repeated Markdown paragraphs while preserving answer order."""

    paragraphs = re.split(r"\n[ \t]*\n+", content.strip())
    unique_paragraphs = []
    seen = set()

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        normalized_lines = []
        for line in paragraph.splitlines():
            line = re.sub(
                r"^\s*(?:[-*+]\s+|\d+[.)]\s+)",
                "",
                line.strip(),
            )
            normalized_line = " ".join(line.split()).casefold()
            normalized_line = normalized_line.rstrip(".!?")
            if normalized_line:
                normalized_lines.append(normalized_line)
        normalized = "\n".join(normalized_lines)
        if normalized in seen:
            continue

        seen.add(normalized)
        unique_paragraphs.append(paragraph)

    headings = re.compile(r"#{1,6}\s+.+")
    answer_paragraphs = []
    for index, paragraph in enumerate(unique_paragraphs):
        if headings.fullmatch(paragraph):
            next_is_heading = (
                index + 1 == len(unique_paragraphs)
                or headings.fullmatch(unique_paragraphs[index + 1])
            )
            if next_is_heading:
                continue
        answer_paragraphs.append(paragraph)

    return "\n\n".join(answer_paragraphs)


# =========================================================
# CHATBOT ORCHESTRATION
# =========================================================

def run_chatbot(
    query: str,
    model: Callable[..., dict[str, Any]],
    tool_registry: Any,
    max_tool_rounds: int = 3,
    retrieved_context: str = "",
) -> AgentResponse:
    """
    Run the PipelineGuard AI chatbot.

    Model interface:
        model(messages=messages, tools=tool_definitions)

    Expected model response:
        {
            "content": "Answer text or None",
            "tool_calls": [
                {
                    "name": "search_knowledge",
                    "arguments": {
                        "query": "Unity Catalog"
                    }
                }
            ]
        }
    """

    # -----------------------------------------------------
    # 1. Validate chatbot configuration
    # -----------------------------------------------------

    configuration_error = _validate_chatbot_configuration(
        model=model,
        max_tool_rounds=max_tool_rounds,
    )

    if configuration_error:
        return _create_response(
            "error",
            configuration_error,
        )

    # -----------------------------------------------------
    # 2. Validate user input and security
    # -----------------------------------------------------

    validated_query, query_error = _validate_query(query)

    if query_error:
        return _create_response(
            "error",
            query_error,
        )

    query = validated_query

    # -----------------------------------------------------
    # 3. Initialize conversation
    # -----------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": build_user_prompt(
                query,
                retrieved_context=retrieved_context,
            ),
        },
    ]

    # -----------------------------------------------------
    # 4. Load approved tool definitions
    # -----------------------------------------------------

    tool_definitions, tool_error = _load_tool_definitions(
        tool_registry
    )

    if tool_error:
        return _create_response(
            "error",
            tool_error,
        )

    # -----------------------------------------------------
    # 5. Model execution and tool orchestration
    # -----------------------------------------------------

    tools_called: list[str] = []
    failed_tools: list[str] = []

    for round_number in range(max_tool_rounds + 1):
        try:
            raw_response = model(
                messages=messages,
                tools=tool_definitions,
            )

            model_response = _validate_model_response(
                raw_response
            )

        except Exception:
            return _create_response(
                "error",
                "Model execution failed. Check the model connection "
                "and configuration.",
            )

        content = model_response["content"] or ""
        tool_calls = model_response["tool_calls"]

        # -------------------------------------------------
        # 6. Handle final model response
        # -------------------------------------------------

        if not tool_calls:
            final_response = _validate_final_response(
                content=content,
                tool_rounds=round_number,
            )
            final_response.metadata["tools_called"] = sorted(set(tools_called))
            final_response.metadata["tool_failures"] = sorted(set(failed_tools))
            if failed_tools:
                final_response.answer += (
                    "\n\nOperational verification could not be completed "
                    f"for: {', '.join(sorted(set(failed_tools)))}."
                )
            return final_response

        # -------------------------------------------------
        # 7. Enforce tool execution limit
        # -------------------------------------------------

        if round_number >= max_tool_rounds:
            return _create_response(
                "insufficient_context",
                "The assistant reached the maximum number of tool rounds.",
                metadata={
                    "max_tool_rounds": max_tool_rounds,
                },
            )

        # -------------------------------------------------
        # 8. Prepare assistant tool calls
        # -------------------------------------------------

        prepared_calls = _prepare_tool_calls(
            tool_calls=tool_calls,
            round_number=round_number,
        )
        tools_called.extend(
            call["name"] for call in prepared_calls
        )

        messages.append({
            "role": "assistant",
            "content": content,
            "tool_calls": prepared_calls,
        })

        # -------------------------------------------------
        # 9. Execute tools and append results
        # -------------------------------------------------

        failed_tools.extend(_append_tool_results(
            messages=messages,
            tool_calls=prepared_calls,
            tool_registry=tool_registry,
        ))

    # -----------------------------------------------------
    # 10. Fallback response
    # -----------------------------------------------------

    return _create_response(
        "insufficient_context",
        "Unable to generate a final answer.",
    )
