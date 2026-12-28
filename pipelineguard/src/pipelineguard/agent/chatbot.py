
import json
from typing import Any, Callable

from pipelineguard.agent.prompts import (
    SYSTEM_PROMPT,
    build_user_prompt,
)
from pipelineguard.agent.guardrails import (
    validate_user_input,
    detect_prompt_injection,
    detect_sensitive_data,
    validate_assistant_output,
)
from pipelineguard.agent.response_schema import AgentResponse


def _create_response(
    status: str,
    answer: str,
    metadata: dict[str, Any] | None = None,
) -> AgentResponse:
    """Create a standardized chatbot response."""

    return AgentResponse(
        status=status,
        answer=answer,
        metadata=metadata or {},
    )


def _validate_model_response(
    response: Any,
) -> dict[str, Any]:
    """Validate the model adapter's response format."""

    if not isinstance(response, dict):
        raise ValueError("Model response must be a dictionary.")

    content = response.get("content")
    tool_calls = response.get("tool_calls", [])

    if content is not None and not isinstance(content, str):
        raise ValueError("Model response content must be a string.")

    if not isinstance(tool_calls, list):
        raise ValueError("Model tool_calls must be a list.")

    for tool_call in tool_calls:
        if not isinstance(tool_call, dict):
            raise ValueError("Each tool call must be a dictionary.")

        name = tool_call.get("name")
        arguments = tool_call.get("arguments")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each tool call must contain a valid name.")

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool call arguments must be a dictionary."
            )

    return {
        "content": content,
        "tool_calls": tool_calls,
    }


def run_chatbot(
    query: str,
    model: Callable[..., dict[str, Any]],
    tool_registry: Any,
    max_tool_rounds: int = 3,
) -> AgentResponse:
    """
    Run the PipelineGuard AI chatbot.

    Model interface:
        model(messages=messages, tools=tool_definitions)

    Expected response:
        {
            "content": "Answer text or None",
            "tool_calls": [
                {
                    "name": "search_knowledge",
                    "arguments": {"query": "Unity Catalog"}
                }
            ]
        }
    """

    # 1. Validate configuration.
    if not callable(model):
        return _create_response(
            "error",
            "The model must be a callable function.",
        )

    if (
        not isinstance(max_tool_rounds, int)
        or isinstance(max_tool_rounds, bool)
        or max_tool_rounds < 0
    ):
        return _create_response(
            "error",
            "max_tool_rounds must be a non-negative integer.",
        )

    # 2. Validate user input.
    try:
        validated_query = validate_user_input(query)

        if isinstance(validated_query, str):
            query = validated_query

    except (TypeError, ValueError) as exc:
        return _create_response("error", str(exc))

    # 3. Apply input security checks.
    if detect_prompt_injection(query):
        return _create_response(
            "error",
            "The request was rejected by the input security checks.",
        )

    if detect_sensitive_data(query):
        return _create_response(
            "error",
            "The request contains potentially sensitive information.",
        )

    # 4. Prepare the conversation.
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": build_user_prompt(query),
        },
    ]

    # 5. Get approved tool definitions.
    try:
        tool_definitions = tool_registry.get_tool_definitions()

        if not isinstance(tool_definitions, list):
            raise ValueError("Tool definitions must be a list.")

    except Exception:
        return _create_response(
            "error",
            "Unable to load approved tool definitions.",
        )

    # 6. Run the model and process tool calls.
    for round_number in range(max_tool_rounds + 1):

        try:
            raw_response = model(
                messages=messages,
                tools=tool_definitions,
            )

            model_response = _validate_model_response(raw_response)

        except Exception:
            return _create_response(
                "error",
                "Model execution failed. Check the model connection "
                "and configuration.",
            )

        content = model_response["content"] or ""
        tool_calls = model_response["tool_calls"]

        # 7. Return the final answer if no tools were requested.
        if not tool_calls:

            if not content.strip():
                return _create_response(
                    "insufficient_context",
                    "The assistant did not return an answer.",
                )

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
                    "tool_rounds": round_number,
                },
            )

        # 8. Prevent unlimited tool execution.
        if round_number >= max_tool_rounds:
            return _create_response(
                "insufficient_context",
                "The assistant reached the maximum number of tool rounds.",
                metadata={
                    "max_tool_rounds": max_tool_rounds,
                },
            )

        # 9. Add the assistant's tool requests.
        messages.append({
            "role": "assistant",
            "content": content,
            "tool_calls": tool_calls,
        })

        # 10. Execute approved tools.
        for index, tool_call in enumerate(tool_calls):

            tool_name = tool_call["name"]
            arguments = tool_call["arguments"]

            tool_call_id = (
                f"round_{round_number}_tool_{index}"
            )

            try:
                result = tool_registry.execute(
                    name=tool_name,
                    arguments=arguments,
                )

                tool_result = {
                    "status": "success",
                    "result": result,
                }

            except Exception:
                tool_result = {
                    "status": "error",
                    "message": "The requested tool could not be executed.",
                }

            # 11. Append the tool result.
            messages.append({
                "role": "tool",
                "name": tool_name,
                "tool_call_id": tool_call_id,
                "content": json.dumps(
                    tool_result,
                    default=str,
                ),
            })

    return _create_response(
        "insufficient_context",
        "Unable to generate a final answer.",
    )
