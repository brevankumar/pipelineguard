
import json
import os
from collections import defaultdict, deque
from typing import Any
from dotenv import load_dotenv

def _create_openai_client():
    """
    Create an OpenAI-compatible client for Databricks Model Serving.
    """
    # Load environment variables from the .env file
    load_dotenv()

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError(
            "Install the OpenAI package using: "
            "python -m pip install openai"
        ) from exc

    token = os.getenv("DATABRICKS_TOKEN")
    base_url = os.getenv("DATABRICKS_BASE_URL")

    if not token:
        raise ValueError("DATABRICKS_TOKEN is not configured.")

    if not base_url:
        raise ValueError("DATABRICKS_BASE_URL is not configured.")

    return OpenAI(
        api_key=token,
        base_url=base_url,
    )


def _normalize_messages(
    messages: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Convert chatbot messages into the format expected by
    the OpenAI-compatible Databricks API.
    """

    normalized = []
    pending_calls = defaultdict(deque)
    call_number = 0

    for message in messages:

        if not isinstance(message, dict):
            raise ValueError(
                "Every conversation message must be a dictionary."
            )

        role = message.get("role")

        if role == "assistant" and message.get("tool_calls"):

            converted_calls = []

            for call in message["tool_calls"]:

                call_number += 1

                if "function" in call:

                    function = call["function"]
                    name = function.get("name")
                    arguments = function.get("arguments", "{}")
                    call_id = call.get("id") or f"call_{call_number}"

                else:

                    name = call.get("name")
                    arguments = call.get("arguments", {})
                    call_id = call.get("id") or f"call_{call_number}"

                    if not isinstance(arguments, str):
                        arguments = json.dumps(arguments)

                if not name:
                    raise ValueError(
                        "Tool call is missing its function name."
                    )

                converted_calls.append({
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": arguments,
                    },
                })

                pending_calls[name].append(call_id)

            normalized.append({
                "role": "assistant",
                "content": message.get("content"),
                "tool_calls": converted_calls,
            })

        elif role == "tool":

            tool_message = dict(message)

            if not tool_message.get("tool_call_id"):

                tool_name = tool_message.get("name")

                if (
                    not tool_name
                    or not pending_calls[tool_name]
                ):
                    raise ValueError(
                        "Cannot match tool response to its "
                        "assistant tool call."
                    )

                tool_message["tool_call_id"] = (
                    pending_calls[tool_name].popleft()
                )

            normalized.append(tool_message)

        else:
            normalized.append(dict(message))

    return normalized


def _extract_model_response(response: Any) -> dict[str, Any]:
    """
    Extract text and tool calls from the model response.
    """

    choices = getattr(response, "choices", None)

    if not choices:
        raise ValueError(
            "Databricks returned an empty model response."
        )

    message = choices[0].message

    content = getattr(message, "content", None)

    raw_tool_calls = (
        getattr(message, "tool_calls", None) or []
    )

    tool_calls = []

    for call in raw_tool_calls:

        function = call.function

        try:
            arguments = json.loads(
                function.arguments or "{}"
            )
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid JSON arguments returned for "
                f"tool '{function.name}'."
            ) from exc

        if not isinstance(arguments, dict):
            raise ValueError(
                f"Arguments for tool '{function.name}' "
                "must be a JSON object."
            )

        tool_calls.append({
            "name": function.name,
            "arguments": arguments,
        })

    return {
        "content": content,
        "tool_calls": tool_calls,
    }


def create_databricks_model(
    endpoint_name: str,
    client: Any = None,
    max_tokens: int = 1024,
    temperature: float = 0.1,
):
    """
    Create a model function compatible with run_chatbot().

    Args:
        endpoint_name: Databricks serving endpoint name.
        client: Optional injected client for testing.
        max_tokens: Maximum response tokens.
        temperature: Model response randomness.

    Returns:
        A callable model function.
    """

    if (
        not isinstance(endpoint_name, str)
        or not endpoint_name.strip()
    ):
        raise ValueError(
            "endpoint_name must be a non-empty string."
        )

    if (
        isinstance(max_tokens, bool)
        or not isinstance(max_tokens, int)
        or max_tokens <= 0
    ):
        raise ValueError(
            "max_tokens must be a positive integer."
        )

    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not 0 <= temperature <= 2
    ):
        raise ValueError(
            "temperature must be between 0 and 2."
        )

    model_client = (
        client if client is not None
        else _create_openai_client()
    )

    def model(messages, tools=None):

        if not isinstance(messages, list) or not messages:
            raise ValueError(
                "messages must be a non-empty list."
            )

        if tools is not None and not isinstance(tools, list):
            raise ValueError(
                "tools must be a list or None."
            )

        normalized_messages = _normalize_messages(messages)

        request = {
            "model": endpoint_name,
            "messages": normalized_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if tools:
            request["tools"] = tools
            request["tool_choice"] = "auto"

        response = (
            model_client.chat.completions.create(**request)
        )

        return _extract_model_response(response)

    return model
