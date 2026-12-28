
"""Native Ollama client adapter for PipelineGuard."""

import os
from typing import Any


DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:0.5b"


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


def _normalize_messages(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Convert PipelineGuard messages into Ollama message format."""

    normalized = []

    for message in messages:
        role = message.get("role")

        if role not in ("system", "user", "assistant", "tool"):
            raise ValueError(f"Unsupported message role: {role}")

        normalized_message = {
            "role": role,
            "content": message.get("content") or "",
        }

        if role == "assistant" and message.get("tool_calls"):
            normalized_calls = []

            for tool_call in message["tool_calls"]:
                function = tool_call.get("function", tool_call)

                arguments = function.get("arguments", {})

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool call arguments must be a dictionary."
                    )

                normalized_calls.append({
                    "function": {
                        "name": function["name"],
                        "arguments": arguments,
                    }
                })

            normalized_message["tool_calls"] = normalized_calls

        normalized.append(normalized_message)

    return normalized


def _extract_model_response(response: Any) -> dict[str, Any]:
    """Convert Ollama's response into PipelineGuard format."""

    if isinstance(response, dict):
        message = response.get("message", {})
        content = message.get("content") or ""
        raw_tool_calls = message.get("tool_calls") or []
    else:
        message = response.message
        content = message.content or ""
        raw_tool_calls = message.tool_calls or []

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


def create_ollama_model(
    model_name: str | None = None,
    host: str | None = None,
    client: Any = None,
    max_tokens: int = 1024,
    temperature: float = 0.1,
):
    """Create a model callable compatible with PipelineGuard chatbot."""

    model_name = model_name or os.getenv(
        "OLLAMA_MODEL",
        DEFAULT_OLLAMA_MODEL,
    )

    host = host or os.getenv(
        "OLLAMA_HOST",
        DEFAULT_OLLAMA_HOST,
    )

    if max_tokens <= 0:
        raise ValueError("max_tokens must be greater than zero")

    if temperature < 0:
        raise ValueError("temperature cannot be negative")

    if not model_name.strip():
        raise ValueError("model_name cannot be empty")

    ollama_client = client or _create_ollama_client(host)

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
