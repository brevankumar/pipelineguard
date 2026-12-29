
import pytest

from pipelineguard.agent.tools import (
    TOOL_DEFINITIONS,
    ToolRegistry,
    create_tool_registry,
)


def test_register_approved_tool():
    registry = ToolRegistry()

    registry.register(
        "search_knowledge",
        lambda query: f"Searching: {query}",
    )

    assert len(registry.get_tool_definitions()) == 1


def test_reject_unapproved_tool():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="not approved"):
        registry.register("delete_database", lambda: None)


def test_reject_non_callable_handler():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="must be callable"):
        registry.register("search_knowledge", "not_callable")


def test_reject_duplicate_registration():
    registry = ToolRegistry()

    registry.register("search_knowledge", lambda query: query)

    with pytest.raises(ValueError, match="already registered"):
        registry.register("search_knowledge", lambda query: query)


def test_execute_registered_tool():
    registry = create_tool_registry({
        "search_knowledge": lambda query: f"Found: {query}"
    })

    result = registry.execute(
        "search_knowledge",
        {"query": "Unity Catalog"},
    )

    assert result == "Found: Unity Catalog"


def test_execute_tool_with_optional_argument():
    registry = create_tool_registry({
        "search_knowledge": lambda query, top_k=5: {
            "query": query,
            "top_k": top_k,
        }
    })

    result = registry.execute(
        "search_knowledge",
        {
            "query": "Delta Lake",
            "top_k": 3,
        },
    )

    assert result["query"] == "Delta Lake"
    assert result["top_k"] == 3


def test_reject_unknown_tool_execution():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="Unknown tool"):
        registry.execute("unknown_tool", {})


def test_reject_unregistered_handler():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="no registered handler"):
        registry.execute("search_knowledge", {
            "query": "Delta Lake"
        })


def test_reject_missing_required_argument():
    registry = create_tool_registry({
        "search_knowledge": lambda query: query
    })

    with pytest.raises(ValueError, match="Missing required arguments"):
        registry.execute("search_knowledge", {})


def test_reject_unexpected_argument():
    registry = create_tool_registry({
        "search_knowledge": lambda query: query
    })

    with pytest.raises(ValueError, match="Unexpected arguments"):
        registry.execute(
            "search_knowledge",
            {
                "query": "Delta Lake",
                "password": "secret",
            },
        )


def test_reject_invalid_argument_type():
    registry = create_tool_registry({
        "search_knowledge": lambda query, top_k=5: query
    })

    with pytest.raises(ValueError, match="must be of type integer"):
        registry.execute(
            "search_knowledge",
            {
                "query": "Delta Lake",
                "top_k": "five",
            },
        )


def test_reject_boolean_as_integer():
    registry = create_tool_registry({
        "search_knowledge": lambda query, top_k=5: query
    })

    with pytest.raises(ValueError, match="must be of type integer"):
        registry.execute(
            "search_knowledge",
            {
                "query": "Delta Lake",
                "top_k": True,
            },
        )


def test_tool_definitions_have_function_format():
    registry = create_tool_registry({
        "get_incidents": lambda: []
    })

    definitions = registry.get_tool_definitions()

    assert definitions[0]["type"] == "function"
    assert definitions[0]["function"]["name"] == "get_incidents"


def test_all_expected_tools_are_defined():
    expected_tools = {
        "search_knowledge",
        "get_incidents",
        "get_job_runs",
        "get_billing_summary",
    }

    assert set(TOOL_DEFINITIONS.keys()) == expected_tools


def test_create_registry_rejects_invalid_handlers():
    with pytest.raises(ValueError, match="Handlers must be a dictionary"):
        create_tool_registry([])
