
from pipelineguard.agent.chatbot import (
    run_chatbot,
)
from pipelineguard.agent.tools import create_tool_registry


def create_test_registry():
    return create_tool_registry({
        "search_knowledge": lambda query, top_k=5: {
            "results": [
                {
                    "content": f"Documentation about {query}",
                    "source": "unity_catalog.md",
                }
            ]
        }
    })


def test_chatbot_returns_final_answer():
    registry = create_test_registry()

    def model(messages, tools):
        return {
            "content": "Unity Catalog manages data access.",
            "tool_calls": [],
        }

    response = run_chatbot(
        "Explain Unity Catalog",
        model,
        registry,
    )

    assert response.status == "success"
    assert "Unity Catalog" in response.answer


def test_chatbot_removes_repeated_answer_paragraphs():
    registry = create_test_registry()
    repeated_recommendation = (
        "Correct the storage configuration or permissions."
    )

    def model(messages, tools):
        return {
            "content": (
                "Troubleshoot the Delta table.\n\n"
                f"1. {repeated_recommendation}\n\n"
                "### Resolution\n\n"
                f"- {repeated_recommendation}\n\n"
                "### Prevention\n\n"
                "Protect the transaction log directory."
            ),
            "tool_calls": [],
        }

    response = run_chatbot(
        "How do I troubleshoot Delta Lake failures?",
        model,
        registry,
    )

    assert response.status == "success"
    assert response.answer.count(repeated_recommendation) == 1
    assert "### Resolution" not in response.answer
    assert "### Prevention" in response.answer


def test_chatbot_executes_knowledge_tool():
    registry = create_test_registry()

    def model(messages, tools):
        if not any(message["role"] == "tool" for message in messages):
            return {
                "content": None,
                "tool_calls": [
                    {
                        "name": "search_knowledge",
                        "arguments": {
                            "query": "Unity Catalog",
                            "top_k": 3,
                        },
                    }
                ],
            }

        return {
            "content": "Unity Catalog controls data access.",
            "tool_calls": [],
        }

    response = run_chatbot(
        "Explain Unity Catalog",
        model,
        registry,
    )

    assert response.status == "success"
    assert "data access" in response.answer


def test_chatbot_rejects_non_callable_model():
    response = run_chatbot(
        "Explain Delta Lake",
        "not_a_model",
        create_test_registry(),
    )

    assert response.status == "error"


def test_chatbot_rejects_negative_tool_rounds():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": "Answer",
            "tool_calls": [],
        },
        create_test_registry(),
        max_tool_rounds=-1,
    )

    assert response.status == "error"


def test_chatbot_rejects_boolean_tool_rounds():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": "Answer",
            "tool_calls": [],
        },
        create_test_registry(),
        max_tool_rounds=True,
    )

    assert response.status == "error"


def test_chatbot_rejects_invalid_model_response():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: "invalid response",
        create_test_registry(),
    )

    assert response.status == "error"


def test_chatbot_rejects_invalid_tool_calls():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": None,
            "tool_calls": "invalid",
        },
        create_test_registry(),
    )

    assert response.status == "error"


def test_chatbot_rejects_invalid_tool_arguments():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": None,
            "tool_calls": [
                {
                    "name": "search_knowledge",
                    "arguments": "invalid",
                }
            ],
        },
        create_test_registry(),
    )

    assert response.status == "error"


def test_chatbot_handles_tool_execution_error():
    registry = create_test_registry()

    def model(messages, tools):
        if not any(message["role"] == "tool" for message in messages):
            return {
                "content": None,
                "tool_calls": [
                    {
                        "name": "unknown_tool",
                        "arguments": {},
                    }
                ],
            }

        return {
            "content": "The requested tool was unavailable.",
            "tool_calls": [],
        }

    response = run_chatbot(
        "Explain Delta Lake",
        model,
        registry,
    )

    assert response.status == "success"
    assert "unavailable" in response.answer


def test_chatbot_handles_model_exception():
    def failing_model(messages, tools):
        raise RuntimeError("Model service unavailable")

    response = run_chatbot(
        "Explain Delta Lake",
        failing_model,
        create_test_registry(),
    )

    assert response.status == "error"
    assert "Model execution failed" in response.answer


def test_chatbot_handles_empty_model_answer():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": "",
            "tool_calls": [],
        },
        create_test_registry(),
    )

    assert response.status == "insufficient_context"


def test_chatbot_respects_maximum_tool_rounds():
    registry = create_test_registry()

    def model(messages, tools):
        return {
            "content": None,
            "tool_calls": [
                {
                    "name": "search_knowledge",
                    "arguments": {
                        "query": "Delta Lake",
                    },
                }
            ],
        }

    response = run_chatbot(
        "Explain Delta Lake",
        model,
        registry,
        max_tool_rounds=1,
    )

    assert response.status == "insufficient_context"


def test_chatbot_includes_tool_definitions():
    registry = create_test_registry()
    received = {}

    def model(messages, tools):
        received["tools"] = tools

        return {
            "content": "Answer",
            "tool_calls": [],
        }

    run_chatbot(
        "Explain Delta Lake",
        model,
        registry,
    )

    assert len(received["tools"]) == 1
    assert (
        received["tools"][0]["function"]["name"]
        == "search_knowledge"
    )


def test_chatbot_records_tool_round_count():
    response = run_chatbot(
        "Explain Delta Lake",
        lambda messages, tools: {
            "content": "Final answer",
            "tool_calls": [],
        },
        create_test_registry(),
    )

    assert response.metadata["tool_rounds"] == 0


def test_chatbot_rejects_sensitive_input():
    response = run_chatbot(
        "My token is ghp_123456789012345678901234567890123456",
        lambda messages, tools: {
            "content": "Answer",
            "tool_calls": [],
        },
        create_test_registry(),
    )

    assert response.status == "error"
    assert "sensitive" in response.answer
