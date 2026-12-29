
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from pipelineguard.agent.ollama_client import (
    DEFAULT_OLLAMA_HOST,
    DEFAULT_OLLAMA_MODEL,
    _create_ollama_client,
    _extract_model_response,
    _normalize_messages,
    create_ollama_model,
)


def make_ollama_response(content="", tool_calls=None):
    """Build a mock Ollama response."""

    message = SimpleNamespace(
        content=content,
        tool_calls=tool_calls or [],
    )

    return SimpleNamespace(message=message)


class TestNormalizeMessages:

    def test_normalizes_system_and_user_messages(self):
        messages = [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Explain Delta Lake."},
        ]

        result = _normalize_messages(messages)

        assert result == [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Explain Delta Lake."},
        ]

    def test_normalizes_assistant_message(self):
        messages = [
            {"role": "assistant", "content": "Hello"}
        ]

        result = _normalize_messages(messages)

        assert result == [
            {"role": "assistant", "content": "Hello"}
        ]

    def test_normalizes_tool_message(self):
        messages = [
            {
                "role": "tool",
                "content": '{"count": 10}',
                "name": "get_incidents",
            }
        ]

        result = _normalize_messages(messages)

        assert result == [
            {
                "role": "tool",
                "content": '{"count": 10}',
            }
        ]

    def test_normalizes_assistant_tool_calls(self):
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "name": "get_incidents",
                        "arguments": {"status": "FAILED"},
                    }
                ],
            }
        ]

        result = _normalize_messages(messages)

        assert result[0]["tool_calls"] == [
            {
                "function": {
                    "name": "get_incidents",
                    "arguments": {"status": "FAILED"},
                }
            }
        ]

    def test_normalizes_nested_tool_call_format(self):
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_knowledge",
                            "arguments": {"query": "Unity Catalog"},
                        }
                    }
                ],
            }
        ]

        result = _normalize_messages(messages)

        assert result[0]["tool_calls"][0]["function"]["name"] == (
            "search_knowledge"
        )

    def test_rejects_unsupported_message_role(self):
        messages = [
            {"role": "unknown", "content": "Invalid"}
        ]

        with pytest.raises(ValueError, match="Unsupported message role"):
            _normalize_messages(messages)

    def test_rejects_non_dictionary_tool_arguments(self):
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "name": "get_incidents",
                        "arguments": '{"status": "FAILED"}',
                    }
                ],
            }
        ]

        with pytest.raises(
            ValueError,
            match="Tool call arguments must be a dictionary",
        ):
            _normalize_messages(messages)


class TestExtractModelResponse:

    def test_extracts_normal_response(self):
        response = make_ollama_response(
            content="Delta Lake supports ACID transactions."
        )

        result = _extract_model_response(response)

        assert result == {
            "content": "Delta Lake supports ACID transactions.",
            "tool_calls": [],
        }

    def test_extracts_empty_response_content(self):
        response = make_ollama_response(content=None)

        result = _extract_model_response(response)

        assert result["content"] == ""
        assert result["tool_calls"] == []

    def test_extracts_tool_call(self):
        tool_call = SimpleNamespace(
            function=SimpleNamespace(
                name="get_incidents",
                arguments={"status": "FAILED"},
            )
        )

        response = make_ollama_response(
            content="",
            tool_calls=[tool_call],
        )

        result = _extract_model_response(response)

        assert result["tool_calls"] == [
            {
                "name": "get_incidents",
                "arguments": {"status": "FAILED"},
            }
        ]

    def test_extracts_multiple_tool_calls(self):
        tool_calls = [
            SimpleNamespace(
                function=SimpleNamespace(
                    name="get_incidents",
                    arguments={"status": "FAILED"},
                )
            ),
            SimpleNamespace(
                function=SimpleNamespace(
                    name="get_job_runs",
                    arguments={"job_id": "123"},
                )
            ),
        ]

        response = make_ollama_response(
            tool_calls=tool_calls
        )

        result = _extract_model_response(response)

        assert len(result["tool_calls"]) == 2
        assert result["tool_calls"][0]["name"] == "get_incidents"
        assert result["tool_calls"][1]["name"] == "get_job_runs"

    def test_extracts_dictionary_response(self):
        response = {
            "message": {
                "content": "PipelineGuard response",
                "tool_calls": [],
            }
        }

        result = _extract_model_response(response)

        assert result == {
            "content": "PipelineGuard response",
            "tool_calls": [],
        }

    def test_rejects_invalid_tool_arguments(self):
        tool_call = SimpleNamespace(
            function=SimpleNamespace(
                name="get_incidents",
                arguments='{"status": "FAILED"}',
            )
        )

        response = make_ollama_response(
            tool_calls=[tool_call]
        )

        with pytest.raises(
            ValueError,
            match="Invalid arguments returned for tool",
        ):
            _extract_model_response(response)


class TestCreateOllamaModel:

    def test_uses_default_configuration(self):
        mock_client = MagicMock()

        create_ollama_model(client=mock_client)

        assert mock_client.chat.call_count == 0

    def test_creates_model_with_custom_configuration(self):
        mock_client = MagicMock()

        model = create_ollama_model(
            model_name="qwen2.5:0.5b",
            host="http://localhost:11434",
            client=mock_client,
            max_tokens=512,
            temperature=0.2,
        )

        assert callable(model)
        assert DEFAULT_OLLAMA_MODEL == "qwen2.5:0.5b"
        assert DEFAULT_OLLAMA_HOST == "http://localhost:11434"

    def test_sends_chat_request(self):
        mock_client = MagicMock()

        mock_client.chat.return_value = make_ollama_response(
            content="Delta Lake is a storage framework."
        )

        model = create_ollama_model(
            client=mock_client
        )

        result = model([
            {"role": "user", "content": "Explain Delta Lake."}
        ])

        mock_client.chat.assert_called_once()

        request = mock_client.chat.call_args.kwargs

        assert request["model"] == DEFAULT_OLLAMA_MODEL
        assert request["messages"] == [
            {
                "role": "user",
                "content": "Explain Delta Lake.",
            }
        ]

        assert result["content"] == (
            "Delta Lake is a storage framework."
        )

    def test_sends_generation_options(self):
        mock_client = MagicMock()

        mock_client.chat.return_value = make_ollama_response(
            content="Hello"
        )

        model = create_ollama_model(
            client=mock_client,
            max_tokens=512,
            temperature=0.3,
        )

        model([
            {"role": "user", "content": "Hello"}
        ])

        request = mock_client.chat.call_args.kwargs

        assert request["options"] == {
            "temperature": 0.3,
            "num_predict": 512,
        }

    def test_sends_tools_when_provided(self):
        mock_client = MagicMock()

        mock_client.chat.return_value = make_ollama_response(
            content=""
        )

        model = create_ollama_model(
            client=mock_client
        )

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_incidents",
                    "description": "Get incidents",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "status": {"type": "string"}
                        },
                    },
                },
            }
        ]

        model(
            [{"role": "user", "content": "Show failed incidents"}],
            tools=tools,
        )

        request = mock_client.chat.call_args.kwargs

        assert request["tools"] == tools

    def test_does_not_send_tools_when_not_provided(self):
        mock_client = MagicMock()

        mock_client.chat.return_value = make_ollama_response(
            content="Hello"
        )

        model = create_ollama_model(
            client=mock_client
        )

        model([
            {"role": "user", "content": "Hello"}
        ])

        request = mock_client.chat.call_args.kwargs

        assert "tools" not in request

    def test_rejects_zero_max_tokens(self):
        with pytest.raises(
            ValueError,
            match="max_tokens must be greater than zero",
        ):
            create_ollama_model(max_tokens=0, client=MagicMock())

    def test_rejects_negative_temperature(self):
        with pytest.raises(
            ValueError,
            match="temperature cannot be negative",
        ):
            create_ollama_model(
                temperature=-0.1,
                client=MagicMock(),
            )

    def test_rejects_empty_model_name(self):
        with pytest.raises(
            ValueError,
            match="model_name cannot be empty",
        ):
            create_ollama_model(
                model_name="   ",
                client=MagicMock(),
            )


def test_create_ollama_client(monkeypatch):
    mock_client_class = MagicMock()

    fake_ollama = SimpleNamespace(
        Client=mock_client_class
    )

    monkeypatch.setitem(
        __import__("sys").modules,
        "ollama",
        fake_ollama,
    )

    client = _create_ollama_client(
        "http://localhost:11434"
    )

    mock_client_class.assert_called_once_with(
        host="http://localhost:11434"
    )

    assert client == mock_client_class.return_value
