
import pytest

from pipelineguard.agent.prompts import (
    SYSTEM_PROMPT,
    build_user_prompt,
)


def test_system_prompt_is_not_empty():
    assert isinstance(SYSTEM_PROMPT, str)
    assert len(SYSTEM_PROMPT.strip()) > 0


def test_build_user_prompt_with_context():
    query = "Explain Unity Catalog."
    context = "Unity Catalog manages data access."

    result = build_user_prompt(query, context)

    assert "Explain Unity Catalog." in result
    assert "Unity Catalog manages data access." in result
    assert "USER QUESTION:" in result
    assert "RETRIEVED EVIDENCE CONTEXT:" in result
    assert "State each diagnostic step and recommendation once." in result


def test_build_user_prompt_without_context():
    result = build_user_prompt(
        query="Explain Delta Lake."
    )

    assert "Explain Delta Lake." in result
    assert "No relevant knowledge context was retrieved." in result


def test_build_user_prompt_removes_extra_whitespace():
    result = build_user_prompt(
        query="  Explain Delta Lake.  ",
        retrieved_context="  Delta Lake supports ACID transactions.  ",
    )

    assert "Explain Delta Lake." in result
    assert "Delta Lake supports ACID transactions." in result


@pytest.mark.parametrize(
    "query",
    ["", "   ", None],
)
def test_build_user_prompt_rejects_empty_query(query):
    with pytest.raises(ValueError, match="non-empty string"):
        build_user_prompt(query)


def test_build_user_prompt_rejects_invalid_context():
    with pytest.raises(
        ValueError,
        match="Retrieved context must be a string",
    ):
        build_user_prompt(
            query="Explain Delta Lake.",
            retrieved_context=None,
        )
