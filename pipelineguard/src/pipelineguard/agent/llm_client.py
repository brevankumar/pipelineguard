
"""Databricks OpenAI-compatible client adapter for PipelineGuard."""

import json
import math
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any

from pipelineguard.common.config import (
    DATABRICKS_BASE_URL,
    DATABRICKS_LLM_ENDPOINT,
    DATABRICKS_TOKEN,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
)

# =========================================================
# DATABRICKS CLIENT
# =========================================================

def _create_openai_client() -> Any:
    """Create an OpenAI-compatible Databricks client."""

    # Import only when the Databricks provider is initialized.
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError(
            "OpenAI Python package is required for the "
            "Databricks provider. "
            "Install it using: python -m pip install openai"
        ) from exc

    if DATABRICKS_TOKEN or DATABRICKS_BASE_URL:
        if not DATABRICKS_TOKEN or not DATABRICKS_BASE_URL:
            raise ValueError(
                "DATABRICKS_TOKEN and DATABRICKS_BASE_URL must be "
                "configured together."
            )
        return OpenAI(
            api_key=DATABRICKS_TOKEN,
            base_url=DATABRICKS_BASE_URL,
        )

    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise ImportError(
            "Configure DATABRICKS_TOKEN and DATABRICKS_BASE_URL, or install "
            "the databricks extra to use the SDK authentication chain."
        ) from exc

    return WorkspaceClient().serving_endpoints.get_open_ai_client()


# =========================================================
# MESSAGE NORMALIZATION
# =========================================================

def _normalize_messages(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Normalize chatbot messages for the Databricks API.

    Preserves existing tool call IDs and matches tool
    responses with their corresponding assistant calls.
    """

    if not isinstance(messages, list):
        raise ValueError("Messages must be a list.")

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

            if not isinstance(message["tool_calls"], list):
                raise ValueError("Tool calls must be a list.")

            converted_calls = []

            for call in message["tool_calls"]:

                if not isinstance(call, dict):
                    raise ValueError(
                        "Every tool call must be a dictionary."
                    )

                call_number += 1

                if "function" in call:

                    function = call["function"]

                    if not isinstance(function, dict):
                        raise ValueError(
                            "Tool function must be a dictionary."
                        )

                    name = function.get("name")
                    arguments = function.get("arguments", {})

                else:

                    name = call.get("name")
                    arguments = call.get("arguments", {})

                if not isinstance(name, str) or not name.strip():
                    raise ValueError(
                        "Tool call is missing its function name."
                    )

                if isinstance(arguments, dict):
                    arguments = json.dumps(arguments)

                elif not isinstance(arguments, str):
                    raise ValueError(
                        "Tool call arguments must be a dictionary "
                        "or JSON string."
                    )

                call_id = (
                    call.get("id")
                    or f"call_{call_number}"
                )

                if not isinstance(call_id, str) or not call_id.strip():
                    raise ValueError(
                        "Tool call ID must be a non-empty string."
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

            tool_name = tool_message.get("name")
            tool_call_id = tool_message.get("tool_call_id")

            if tool_call_id:

                # Remove the explicitly matched ID from
                # the pending queue when it is present.
                if tool_name and tool_name in pending_calls:
                    try:
                        pending_calls[tool_name].remove(
                            tool_call_id
                        )
                    except ValueError:
                        pass

            else:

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


# =========================================================
# MODEL RESPONSE EXTRACTION
# =========================================================

def _extract_model_response(
    response: Any,
) -> dict[str, Any]:
    """
    Convert a Databricks response into PipelineGuard's
    standard chatbot response format.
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

        raw_arguments = function.arguments or "{}"

        try:
            if isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                arguments = json.loads(raw_arguments)

        except (json.JSONDecodeError, TypeError) as exc:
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


# =========================================================
# DATABRICKS MODEL FACTORY
# =========================================================

def create_databricks_model(
    endpoint_name: str = DATABRICKS_LLM_ENDPOINT,
    client: Any = None,
    max_tokens: int = LLM_MAX_TOKENS,
    temperature: float = LLM_TEMPERATURE,
) -> Callable:
    """
    Create a model callable compatible with run_chatbot().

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
        or not math.isfinite(temperature)
        or not 0 <= temperature <= 2
    ):
        raise ValueError(
            "temperature must be a finite number between 0 and 2."
        )

    model_client = (
        client
        if client is not None
        else _create_openai_client()
    )

    def model(
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Execute a Databricks chat completion."""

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

        response = model_client.chat.completions.create(
            **request
        )

        return _extract_model_response(response)

    return model
