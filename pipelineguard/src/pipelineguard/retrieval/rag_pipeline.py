
import json
import re
from typing import Any

from pipelineguard.agent.chatbot import run_chatbot
from pipelineguard.agent.guardrails import (
    detect_prompt_injection,
    validate_user_input,
)
from pipelineguard.agent.llm_client import create_databricks_model
from pipelineguard.agent.ollama_client import create_ollama_model
from pipelineguard.agent.tool_handlers import (
    create_pipelineguard_tool_registry,
)
from pipelineguard.common.config import (
    DATABRICKS_LLM_ENDPOINT,
    LLM_PROVIDER,
    OLLAMA_HOST,
    OLLAMA_MODEL,
    RETRIEVAL_PROVIDER,
)
from pipelineguard.retrieval.knowledge_search import search_knowledge


class PipelineGuardServiceError(RuntimeError):
    """A safe, actionable error from a configured PipelineGuard service."""


def _create_model() -> tuple[Any, str]:
    if LLM_PROVIDER == "ollama":
        return (
            create_ollama_model(
                model_name=OLLAMA_MODEL,
                host=OLLAMA_HOST,
            ),
            OLLAMA_MODEL,
        )
    if LLM_PROVIDER == "databricks":
        if not DATABRICKS_LLM_ENDPOINT:
            raise PipelineGuardServiceError(
                "DATABRICKS_LLM_ENDPOINT is required when "
                "LLM_PROVIDER=databricks."
            )
        return create_databricks_model(
            endpoint_name=DATABRICKS_LLM_ENDPOINT,
        ), DATABRICKS_LLM_ENDPOINT
    raise PipelineGuardServiceError(
        f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}"
    )


def _format_context(chunks: list[dict[str, Any]]) -> str:
    parts = []
    for chunk in chunks:
        content = chunk.get("content")
        if not isinstance(content, str) or not content.strip():
            continue
        parts.append(
            f"Source: {chunk.get('source', 'Unknown source')}\n"
            f"Document ID: {chunk.get('document_id', 'unknown')}\n"
            f"Evidence:\n{content}"
        )
    return "\n\n".join(parts)


def _job_id_from_question(question: str) -> int | None:
    match = re.search(
        r"\bjob(?:\s+id|_id)?\s*[:#=]?\s*(\d+)\b",
        question,
        flags=re.IGNORECASE,
    )
    return int(match.group(1)) if match is not None else None


def _requests_live_incidents(question: str) -> bool:
    return re.search(
        r"\b(?:incidents?|recent (?:job )?failures?|failed jobs?|"
        r"job failures?|pipeline failures?)\b",
        question,
        flags=re.IGNORECASE,
    ) is not None


def ask_pipelineguard(
    question: str,
    top_k: int = 5,
    model: Any = None,
    tool_registry: Any = None,
) -> dict[str, Any]:
    """
    Retrieve knowledge and run the tool-enabled PipelineGuard assistant.
    """

    # Validate question
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):
        raise ValueError("top_k must be a positive integer.")

    question = validate_user_input(question)
    if detect_prompt_injection(question):
        raise ValueError(
            "The request was rejected by the input security checks."
        )

    try:
        retrieved_chunks = search_knowledge(
            query=question,
            top_k=top_k,
        )
    except (ImportError, OSError, RuntimeError, TimeoutError, ValueError) as exc:
        raise PipelineGuardServiceError(
            "Knowledge retrieval failed using "
            f"RETRIEVAL_PROVIDER={RETRIEVAL_PROVIDER} "
            f"({type(exc).__name__}). Check provider configuration, "
            "credentials, and index availability."
        ) from exc

    if model is None:
        try:
            model, model_name = _create_model()
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            if isinstance(exc, PipelineGuardServiceError):
                raise
            raise PipelineGuardServiceError(
                f"LLM initialization failed using LLM_PROVIDER={LLM_PROVIDER} "
                f"({type(exc).__name__}). Check model configuration."
            ) from exc
    else:
        model_name = (
            OLLAMA_MODEL
            if LLM_PROVIDER == "ollama"
            else DATABRICKS_LLM_ENDPOINT or "injected-model"
        )

    registry = (
        tool_registry
        if tool_registry is not None
        else create_pipelineguard_tool_registry()
    )
    context = _format_context(retrieved_chunks)
    tools_used: list[str] = []
    tool_failures: list[str] = []
    operational_evidence: list[tuple[str, dict[str, Any]]] = []
    job_id = _job_id_from_question(question)
    if job_id is not None or _requests_live_incidents(question):
        tool_name = "get_job_runs" if job_id is not None else "get_incidents"
        arguments = (
            {"job_id": job_id, "limit": 20}
            if job_id is not None
            else {"limit": 20}
        )
        try:
            evidence = registry.execute(tool_name, arguments)
            operational_evidence.append(
                ("Databricks Jobs API", evidence)
            )
            tools_used.append(tool_name)
            context += (
                "\n\nLIVE OPERATIONAL EVIDENCE "
                f"({tool_name}, Databricks Jobs API):\n"
                + json.dumps(evidence, ensure_ascii=False, default=str)
            )
        except (
            OSError,
            RuntimeError,
            TimeoutError,
            ValueError,
        ):
            tool_failures.append(tool_name)

    agent_response = run_chatbot(
        query=question,
        model=model,
        tool_registry=registry,
        retrieved_context=context,
    )
    if tool_failures:
        agent_response.answer += (
            "\n\nOperational verification could not be completed "
            f"for: {', '.join(sorted(set(tool_failures)))}."
        )

    sources = list(dict.fromkeys(
        chunk["source"]
        for chunk in retrieved_chunks
        if isinstance(chunk.get("source"), str)
    ))
    retrieval_details = [
        {
            "source": chunk.get("source", "Unknown source"),
            "similarity_score": chunk.get("similarity_score"),
            "content": chunk.get("content", ""),
        }
        for chunk in retrieved_chunks
        if isinstance(chunk.get("content"), str)
    ]
    for source, evidence in operational_evidence:
        sources.append(source)
        retrieval_details.append({
            "source": source,
            "similarity_score": None,
            "content": json.dumps(
                evidence,
                ensure_ascii=False,
                default=str,
            ),
        })

    return {
        "question": question,
        "answer": agent_response.answer,
        "sources": sources,
        "model": model_name,
        "retrieved_chunks": len(retrieved_chunks),
        "retrieval_details": retrieval_details,
        "retrieval_stats": {
            "total_chunks": len(retrieved_chunks),
            "provider": RETRIEVAL_PROVIDER,
        },
        "status": agent_response.status,
        "tools_used": sorted(set(
            tools_used + agent_response.metadata.get("tools_called", [])
        )),
        "tool_failures": sorted(set(
            tool_failures + agent_response.metadata.get("tool_failures", [])
        )),
    }
