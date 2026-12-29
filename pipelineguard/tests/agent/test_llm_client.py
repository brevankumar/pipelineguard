
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pipelineguard.agent.llm_client import (
    _extract_model_response,
    _normalize_messages,
    create_databricks_model,
)


def create_fake_response(content="Hello from AI", tool_calls=None):
    """Create a mocked Databricks model response."""

    message = SimpleNamespace(
        content=content,
        tool_calls=tool_calls or [],
    )

    choice = SimpleNamespace(message=message)

    return SimpleNamespace(choices=[choice])


def create_fake_tool_call(
    name="search_knowledge",
    arguments='{"query": "Unity Catalog"}',
):
    """Create a mocked model tool call."""

    function = SimpleNamespace(
        name=name,
        arguments=arguments,
    )

    return SimpleNamespace(function=function)


def create_fake_client(response):
    """Create a mocked OpenAI-compatible client."""

    client = Mock()

    client.chat.completions.create.return_value = response

    return client


def test_create_databricks_model_returns_callable():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    assert callable(model)


def test_model_returns_text_response():
    client = create_fake_client(
        create_fake_response(content="PipelineGuard is ready.")
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    result = model([
        {
            "role": "user",
            "content": "Explain PipelineGuard",
        }
    ])

    assert result["content"] == "PipelineGuard is ready."
    assert result["tool_calls"] == []


def test_model_sends_correct_endpoint_name():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="my-chat-endpoint",
        client=client,
    )

    model([
        {
            "role": "user",
            "content": "Hello",
        }
    ])

    request = client.chat.completions.create.call_args.kwargs

    assert request["model"] == "my-chat-endpoint"


def test_model_sends_conversation_messages():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    messages = [
        {
            "role": "user",
            "content": "Explain Unity Catalog",
        }
    ]

    model(messages)

    request = client.chat.completions.create.call_args.kwargs

    assert request["messages"] == messages


def test_model_sends_tool_definitions():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_knowledge",
                "description": "Search knowledge documents",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    },
                    "required": ["query"],
                },
            },
        }
    ]

    model(
        [{"role": "user", "content": "Search Unity Catalog"}],
        tools=tools,
    )

    request = client.chat.completions.create.call_args.kwargs

    assert request["tools"] == tools
    assert request["tool_choice"] == "auto"


def test_model_extracts_tool_call():
    response = create_fake_response(
        content=None,
        tool_calls=[
            create_fake_tool_call()
        ],
    )

    client = create_fake_client(response)

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    result = model([
        {
            "role": "user",
            "content": "Find Unity Catalog documentation",
        }
    ])

    assert result["content"] is None

    assert result["tool_calls"] == [
        {
            "name": "search_knowledge",
            "arguments": {
                "query": "Unity Catalog"
            },
        }
    ]


def test_model_normalizes_tool_messages():
    messages = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "name": "search_knowledge",
                    "arguments": {
                        "query": "Unity Catalog"
                    },
                }
            ],
        },
        {
            "role": "tool",
            "name": "search_knowledge",
            "content": "Found three documents.",
        },
    ]

    result = _normalize_messages(messages)

    assert result[0]["tool_calls"][0]["id"] == "call_1"

    assert (
        result[0]["tool_calls"][0]["function"]["name"]
        == "search_knowledge"
    )

    assert result[1]["tool_call_id"] == "call_1"


def test_invalid_endpoint_name():
    with pytest.raises(ValueError):
        create_databricks_model(
            endpoint_name="",
            client=Mock(),
        )


def test_invalid_max_tokens():
    with pytest.raises(ValueError):
        create_databricks_model(
            endpoint_name="test-endpoint",
            max_tokens=0,
            client=Mock(),
        )


def test_invalid_temperature():
    with pytest.raises(ValueError):
        create_databricks_model(
            endpoint_name="test-endpoint",
            temperature=3,
            client=Mock(),
        )


def test_empty_messages_are_rejected():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    with pytest.raises(ValueError):
        model([])


def test_invalid_tools_are_rejected():
    client = create_fake_client(
        create_fake_response()
    )

    model = create_databricks_model(
        endpoint_name="test-endpoint",
        client=client,
    )

    with pytest.raises(ValueError):
        model(
            [{"role": "user", "content": "Hello"}],
            tools="invalid",
        )


def test_empty_model_response_is_rejected():
    response = SimpleNamespace(choices=[])

    with pytest.raises(ValueError):
        _extract_model_response(response)


def test_invalid_tool_arguments_are_rejected():
    response = create_fake_response(
        content=None,
        tool_calls=[
            create_fake_tool_call(
                arguments="invalid-json"
            )
        ],
    )

    with pytest.raises(ValueError):
        _extract_model_response(response)
