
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
from pipelineguard.detection.rca import diagnose_task_failure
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


def _format_failure_analysis(diagnostics: list[Any]) -> list[str]:
    grouped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for diagnostic in diagnostics:
        if not isinstance(diagnostic, dict):
            continue
        task = str(diagnostic.get("task_key", "unknown"))
        diagnosis = diagnose_task_failure(diagnostic)
        key = (
            task,
            diagnosis["category"],
            diagnosis["cause"],
            diagnosis["recommendation"],
        )
        group = grouped.setdefault(
            key,
            {
                "diagnosis": diagnosis,
                "run_ids": [],
            },
        )
        run_id = diagnostic.get("run_id")
        if run_id is not None and str(run_id) not in group["run_ids"]:
            group["run_ids"].append(str(run_id))

    lines = ["Failure diagnosis:"]
    for (task, _, _, _), group in grouped.items():
        diagnosis = group["diagnosis"]
        runs = group["run_ids"]
        run_text = f" (runs {', '.join(runs)})" if runs else ""
        certainty = diagnosis["certainty"]
        prefix = (
            "Confirmed cause"
            if certainty == "confirmed"
            else "Likely cause"
            if certainty == "likely"
            else "Root cause not established"
        )
        lines.append(
            f"- Task {task}{run_text}: {prefix} — {diagnosis['cause']}"
        )
        action_label = (
            "Recommended fix"
            if certainty != "unknown"
            else "Next step"
        )
        lines.append(
            f"  {action_label}: {diagnosis['recommendation']}"
        )
    return lines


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
        r"job failures?|pipeline failures?|"
        r"recent (?:databricks )?(?:job )?runs? failures?|"
        r"failed (?:databricks )?(?:job )?runs?|"
        r"(?:issues?|problems?) (?:are there )?(?:with|in|from|across) "
        r"(?:the )?"
        r"(?:(?:recent|latest) )?(?:databricks )?(?:job )?runs?|"
        r"(?:job )?run (?:issues?|problems?))\b",
        question,
        flags=re.IGNORECASE,
    ) is not None


def _format_job_run_answer(evidence: dict[str, Any]) -> str:
    """Create a factual job summary directly from Jobs API evidence."""
    job_id = evidence.get("job_id", "unknown")
    lines = [f"Live Databricks job-run results for job {job_id}."]
    latest_run = evidence.get("latest_run")

    if isinstance(latest_run, dict):
        latest_status = latest_run.get("status", "UNKNOWN")
        latest_run_id = latest_run.get("run_id", "unknown")
        lines.append(
            f"Latest observed run: {latest_status} (run ID {latest_run_id})."
        )
        start_time = latest_run.get("start_time")
        duration = latest_run.get("duration_seconds")
        if start_time:
            lines.append(f"Started: {start_time}.")
        if isinstance(duration, (int, float)) and not isinstance(duration, bool):
            lines.append(f"Duration: {duration} seconds.")

        latest_tasks = evidence.get("latest_run_tasks", [])
        if isinstance(latest_tasks, list) and latest_tasks:
            task_statuses = [
                f"{task.get('task_key', 'unknown')}: "
                f"{task.get('task_status', 'UNKNOWN')}"
                for task in latest_tasks
                if isinstance(task, dict)
            ]
            if task_statuses:
                lines.append(
                    "Latest run task statuses: "
                    + "; ".join(task_statuses)
                    + "."
                )
    else:
        lines.append(
            str(evidence.get("message", "No job runs were returned."))
        )

    failed_runs = evidence.get("failed_runs", [])
    failed_tasks = evidence.get("failed_tasks", [])
    if isinstance(failed_runs, list) and failed_runs:
        lines.append(
            f"Other failed runs in the returned history: {len(failed_runs)}."
        )
        for run in failed_runs:
            if not isinstance(run, dict):
                continue
            run_id = run.get("run_id", "unknown")
            run_tasks = [
                task for task in failed_tasks
                if isinstance(task, dict) and task.get("run_id") == run_id
            ] if isinstance(failed_tasks, list) else []
            task_keys = sorted({
                str(task.get("task_key", "unknown"))
                for task in run_tasks
            })
            detail = (
                f"Failed task(s): {', '.join(task_keys)}. "
                if task_keys
                else ""
            )
            lines.append(
                f"- Run {run_id} ({run.get('status', 'UNKNOWN')}): "
                f"{detail or 'No task-level error detail was returned'}"
            )
    else:
        lines.append("No failed runs were returned in this history window.")

    diagnostics = evidence.get("failed_task_diagnostics", [])
    if isinstance(diagnostics, list) and diagnostics:
        lines.extend(_format_failure_analysis(diagnostics))

    omitted_diagnostics = evidence.get("diagnostic_tasks_omitted", 0)
    if isinstance(omitted_diagnostics, int) and omitted_diagnostics > 0:
        lines.append(
            f"Detailed task output was not fetched for "
            f"{omitted_diagnostics} additional failed task runs because "
            "the per-response diagnostic limit was reached."
        )

    previous_success = evidence.get("previous_successful_run")
    if isinstance(previous_success, dict):
        lines.append(
            "Previous successful run: "
            f"{previous_success.get('run_id', 'unknown')} "
            f"({previous_success.get('start_time', 'time unavailable')})."
        )

    evidence_note = evidence.get("evidence_note")
    if isinstance(evidence_note, str) and evidence_note:
        lines.append(evidence_note)
    if isinstance(failed_runs, list) and failed_runs:
        if not diagnostics:
            lines.append(
                "Databricks returned no failed-task output details. "
                "The task run output or pipeline update event log may be "
                "needed to determine the root cause."
            )

    return "\n".join(lines)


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

    job_id = _job_id_from_question(question)
    if model is None and job_id is None:
        try:
            model, model_name = _create_model()
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            if isinstance(exc, PipelineGuardServiceError):
                raise
            raise PipelineGuardServiceError(
                f"LLM initialization failed using LLM_PROVIDER={LLM_PROVIDER} "
                f"({type(exc).__name__}). Check model configuration."
            ) from exc
    elif job_id is not None:
        model_name = "PipelineGuard live evidence summary"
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

    if job_id is not None:
        if operational_evidence:
            answer = _format_job_run_answer(operational_evidence[0][1])
            status = "success"
        else:
            answer = (
                f"Live Databricks run history for job {job_id} could not "
                "be verified. No run status or failure details are reported."
            )
            status = "unverified"
    else:
        agent_response = run_chatbot(
            query=question,
            model=model,
            tool_registry=registry,
            retrieved_context=context,
        )
        answer = agent_response.answer
        status = agent_response.status
        if tool_failures:
            answer += (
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
            "content": _format_job_run_answer(evidence),
        })

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "model": model_name,
        "retrieved_chunks": len(retrieved_chunks),
        "retrieval_details": retrieval_details,
        "retrieval_stats": {
            "total_chunks": len(retrieved_chunks),
            "provider": RETRIEVAL_PROVIDER,
        },
        "status": status,
        "tools_used": sorted(set(
            tools_used + (
                agent_response.metadata.get("tools_called", [])
                if job_id is None
                else []
            )
        )),
        "tool_failures": sorted(set(
            tool_failures + (
                agent_response.metadata.get("tool_failures", [])
                if job_id is None
                else []
            )
        )),
    }
