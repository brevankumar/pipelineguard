
"""Native Ollama client adapter for PipelineGuard."""

import math
import os
from collections.abc import Callable
from typing import Any

# =========================================================
# DEFAULT CONFIGURATION
# =========================================================

DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:0.5b"


# =========================================================
# CLIENT INITIALIZATION
# =========================================================

def _create_ollama_client(host: str) -> Any:
    """Create a native Ollama client."""

    try:
        import ollama
    except ImportError as exc:
        raise ImportError(
            "Ollama Python package is required. "
            "Install it using: python -m pip install ollama"
        ) from exc

    return ollama.Client(host=host)


# =========================================================
# MESSAGE NORMALIZATION
# =========================================================

def _normalize_messages(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Convert PipelineGuard messages into Ollama message format."""

    if not isinstance(messages, list):
        raise ValueError("Messages must be a list.")

    normalized = []

    supported_roles = {
        "system",
        "user",
        "assistant",
        "tool",
    }

    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("Each message must be a dictionary.")

        role = message.get("role")

        if role not in supported_roles:
            raise ValueError(f"Unsupported message role: {role}")

        content = message.get("content") or ""

        if not isinstance(content, str):
            raise ValueError("Message content must be a string.")

        normalized_message = {
            "role": role,
            "content": content,
        }

        # Normalize assistant tool calls.
        if role == "assistant" and message.get("tool_calls"):
            raw_tool_calls = message["tool_calls"]

            if not isinstance(raw_tool_calls, list):
                raise ValueError("Tool calls must be a list.")

            normalized_calls = []

            for tool_call in raw_tool_calls:
                if not isinstance(tool_call, dict):
                    raise ValueError(
                        "Each tool call must be a dictionary."
                    )

                function = tool_call.get("function", tool_call)

                if not isinstance(function, dict):
                    raise ValueError(
                        "Tool call function must be a dictionary."
                    )

                name = function.get("name")
                arguments = function.get("arguments", {})

                if not isinstance(name, str) or not name.strip():
                    raise ValueError(
                        "Tool call name must be a non-empty string."
                    )

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool call arguments must be a dictionary."
                    )

                normalized_calls.append({
                    "function": {
                        "name": name,
                        "arguments": arguments,
                    }
                })

            normalized_message["tool_calls"] = normalized_calls

        normalized.append(normalized_message)

    return normalized


# =========================================================
# MODEL RESPONSE NORMALIZATION
# =========================================================

def _extract_model_response(
    response: Any,
) -> dict[str, Any]:
    """Convert Ollama's response into PipelineGuard format."""

    if isinstance(response, dict):
        message = response.get("message", {})
    else:
        message = response.message

    if isinstance(message, dict):
        content = message.get("content") or ""
        raw_tool_calls = message.get("tool_calls") or []
    else:
        content = message.content or ""
        raw_tool_calls = message.tool_calls or []

    if not isinstance(content, str):
        raise ValueError("Ollama response content must be a string.")

    if not isinstance(raw_tool_calls, list):
        raise ValueError("Ollama tool calls must be a list.")

    tool_calls = []

    for tool_call in raw_tool_calls:
        if isinstance(tool_call, dict):
            function = tool_call.get("function", {})
        else:
            function = tool_call.function

        if isinstance(function, dict):
            name = function.get("name")
            arguments = function.get("arguments", {})
        else:
            name = function.name
            arguments = function.arguments

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Ollama returned an invalid tool name.")

        if not isinstance(arguments, dict):
            raise ValueError(
                f"Invalid arguments returned for tool: {name}"
            )

        tool_calls.append({
            "name": name,
            "arguments": arguments,
        })

    return {
        "content": content,
        "tool_calls": tool_calls,
    }


# =========================================================
# MODEL FACTORY
# =========================================================

def create_ollama_model(
    model_name: str | None = None,
    host: str | None = None,
    client: Any = None,
    max_tokens: int = 1024,
    temperature: float = 0.1,
) -> Callable:
    """Create a model callable compatible with PipelineGuard chatbot."""

    model_name = (
        model_name
        if model_name is not None
        else os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
    )

    host = (
        host
        if host is not None
        else os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST)
    )

    if not isinstance(model_name, str) or not model_name.strip():
        raise ValueError("model_name cannot be empty")

    if not isinstance(host, str) or not host.strip():
        raise ValueError("host must be a non-empty string.")

    if (
        isinstance(max_tokens, bool)
        or not isinstance(max_tokens, int)
        or max_tokens <= 0
    ):
        raise ValueError("max_tokens must be greater than zero")

    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not math.isfinite(temperature)
        or temperature < 0
    ):
        raise ValueError(
            "temperature cannot be negative"
        )

    ollama_client = (
        client
        if client is not None
        else _create_ollama_client(host)
    )

    def model(
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Generate a response using the local Ollama model."""

        request = {
            "model": model_name,
            "messages": _normalize_messages(messages),
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        if tools:
            request["tools"] = tools

        response = ollama_client.chat(**request)

        return _extract_model_response(response)

    return model
