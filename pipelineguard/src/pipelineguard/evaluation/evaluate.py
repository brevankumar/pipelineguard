
"""Evaluation orchestration for PipelineGuard.

Supports:
- Retrieval evaluation against known relevant document IDs.
- Agent response evaluation.
- Evaluation dataset loading from JSON.
- Aggregated evaluation summaries.

Run built-in self-tests:
    python -m pipelineguard.evaluation.evaluate
"""

import json
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from pipelineguard.evaluation.metrics import (
    evaluate_retrieval,
)


# -------------------------------------------------------------------
# Validation helpers
# -------------------------------------------------------------------

def _validate_dataset(dataset: Sequence[Mapping[str, Any]]) -> None:
    """Validate a collection of evaluation records."""
    if isinstance(dataset, (str, bytes)):
        raise TypeError("dataset must be a sequence of records.")

    if not isinstance(dataset, Sequence):
        raise TypeError("dataset must be a sequence.")

    for index, record in enumerate(dataset):
        if not isinstance(record, Mapping):
            raise TypeError(
                f"Dataset record at index {index} must be a mapping."
            )

        query = record.get("query")

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                f"Dataset record at index {index} requires a non-empty query."
            )


def _validate_callable(
    function: Callable[..., Any],
    name: str,
) -> None:
    """Validate a callable dependency."""
    if not callable(function):
        raise TypeError(f"{name} must be callable.")


def _extract_document_ids(
    retrieved_results: Sequence[Any],
) -> list[str]:
    """Extract document IDs from retrieved chunks or string IDs."""
    if isinstance(retrieved_results, (str, bytes)):
        raise TypeError("Retriever must return a sequence of results.")

    if not isinstance(retrieved_results, Sequence):
        raise TypeError("Retriever must return a sequence.")

    document_ids = []

    for index, result in enumerate(retrieved_results):
        if isinstance(result, str):
            document_id = result

        elif isinstance(result, Mapping):
            document_id = result.get("document_id")

            if document_id is None:
                document_id = result.get("doc_id")

        else:
            raise TypeError(
                f"Retrieved result at index {index} must be a string "
                "or mapping."
            )

        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError(
                f"Retrieved result at index {index} has no valid document ID."
            )

        document_ids.append(document_id)

    return document_ids


def _extract_agent_response(
    response: Any,
) -> dict[str, Any]:
    """Normalize AgentResponse objects and dictionary responses."""
    if isinstance(response, Mapping):
        result = dict(response)

    elif hasattr(response, "to_dict") and callable(response.to_dict):
        result = response.to_dict()

    else:
        raise TypeError(
            "Agent must return an AgentResponse or dictionary."
        )

    status = result.get("status")
    answer = result.get("answer")
    sources = result.get("sources", [])

    if status not in {"success", "error", "insufficient_context"}:
        raise ValueError("Agent response contains an invalid status.")

    if not isinstance(answer, str):
        raise ValueError("Agent response answer must be a string.")

    if not isinstance(sources, list):
        raise ValueError("Agent response sources must be a list.")

    return result


# -------------------------------------------------------------------
# Evaluation dataset loading
# -------------------------------------------------------------------

def load_evaluation_dataset(
    file_path: str | Path,
) -> list[dict[str, Any]]:
    """Load an evaluation dataset from a JSON array.

    Expected format:
    [
        {
            "query": "Why did the Databricks job fail?",
            "relevant_document_ids": ["doc_001", "doc_002"]
        }
    ]

    This loader does not modify or ingest evaluation data into
    the operational Bronze/Silver/Gold pipeline.
    """
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON evaluation dataset: {path}"
        ) from exc

    if not isinstance(dataset, list):
        raise ValueError(
            "Evaluation dataset must contain a JSON array of records."
        )

    _validate_dataset(dataset)

    return [dict(record) for record in dataset]


# -------------------------------------------------------------------
# Retrieval evaluation
# -------------------------------------------------------------------

def evaluate_retrieval_dataset(
    dataset: Sequence[Mapping[str, Any]],
    retrieve_fn: Callable[[str], Sequence[Any]],
    k: int = 5,
) -> dict[str, Any]:
    """Evaluate retrieval results against relevant document IDs.

    Each dataset record must contain:
        query
        relevant_document_ids

    retrieve_fn receives the query and must return either:
        - A sequence of document ID strings.
        - A sequence of mappings containing document_id or doc_id.
    """
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an integer.")

    if k <= 0:
        raise ValueError("k must be greater than zero.")

    _validate_dataset(dataset)
    _validate_callable(retrieve_fn, "retrieve_fn")

    if not dataset:
        return {
            "dataset_size": 0,
            "evaluated_queries": 0,
            "failed_queries": 0,
            "summary": {
                f"precision@{k}": 0.0,
                f"recall@{k}": 0.0,
                "mrr": 0.0,
            },
            "results": [],
        }

    results = []
    errors = []

    for index, record in enumerate(dataset):
        query = record["query"]
        relevant_documents = record.get("relevant_document_ids")

        if not isinstance(relevant_documents, (list, tuple, set)):
            raise ValueError(
                f"Record {index} requires relevant_document_ids "
                "as a list, tuple, or set."
            )

        try:
            retrieved = retrieve_fn(query)
            document_ids = _extract_document_ids(retrieved)

            metrics = evaluate_retrieval(
                ranked_results=document_ids,
                relevant_documents=relevant_documents,
                k=k,
            )

            results.append({
                "query": query,
                "retrieved_document_ids": document_ids,
                "relevant_document_ids": list(relevant_documents),
                "metrics": metrics,
                "status": "success",
            })

        except Exception as exc:
            errors.append({
                "query": query,
                "error": str(exc),
            })

    evaluated_count = len(results)

    if evaluated_count:
        average_precision = sum(
            item["metrics"][f"precision@{k}"]
            for item in results
        ) / evaluated_count

        average_recall = sum(
            item["metrics"][f"recall@{k}"]
            for item in results
        ) / evaluated_count

        mrr = sum(
            item["metrics"]["reciprocal_rank"]
            for item in results
        ) / evaluated_count

    else:
        average_precision = 0.0
        average_recall = 0.0
        mrr = 0.0

    return {
        "dataset_size": len(dataset),
        "evaluated_queries": evaluated_count,
        "failed_queries": len(errors),
        "summary": {
            f"precision@{k}": average_precision,
            f"recall@{k}": average_recall,
            "mrr": mrr,
        },
        "results": results,
        "errors": errors,
    }


# -------------------------------------------------------------------
# Agent evaluation
# -------------------------------------------------------------------

def evaluate_agent_dataset(
    dataset: Sequence[Mapping[str, Any]],
    agent_fn: Callable[[str], Any],
) -> dict[str, Any]:
    """Evaluate chatbot execution and response structure.

    Each dataset record must contain:
        query

    agent_fn receives the query and should return an AgentResponse
    object or a dictionary with status, answer, and sources.

    This measures execution outcomes and response coverage.
    It does not independently measure factual correctness,
    faithfulness, or semantic answer quality.
    """
    _validate_dataset(dataset)
    _validate_callable(agent_fn, "agent_fn")

    status_counts = Counter()
    results = []
    errors = []

    for index, record in enumerate(dataset):
        query = record["query"]

        try:
            raw_response = agent_fn(query)
            response = _extract_agent_response(raw_response)

            status = response["status"]
            answer = response["answer"]
            sources = response.get("sources", [])

            source_count = len(sources)

            result = {
                "query": query,
                "status": status,
                "answer_present": bool(answer.strip()),
                "source_count": source_count,
            }

            status_counts[status] += 1
            results.append(result)

        except Exception as exc:
            errors.append({
                "query": query,
                "record_index": index,
                "error": str(exc),
            })

    evaluated_count = len(results)

    successful = status_counts["success"]
    insufficient = status_counts["insufficient_context"]
    failed_responses = status_counts["error"]

    answers_present = sum(
        item["answer_present"] for item in results
    )

    responses_with_sources = sum(
        item["source_count"] > 0 for item in results
    )

    return {
        "dataset_size": len(dataset),
        "evaluated_queries": evaluated_count,
        "execution_errors": len(errors),
        "summary": {
            "successful_responses": successful,
            "error_responses": failed_responses,
            "insufficient_context_responses": insufficient,
            "success_rate": (
                successful / evaluated_count
                if evaluated_count else 0.0
            ),
            "answer_presence_rate": (
                answers_present / evaluated_count
                if evaluated_count else 0.0
            ),
            "source_coverage_rate": (
                responses_with_sources / evaluated_count
                if evaluated_count else 0.0
            ),
        },
        "results": results,
        "errors": errors,
    }


# -------------------------------------------------------------------
# Built-in self-tests
# -------------------------------------------------------------------

def run_self_tests() -> None:
    """Run evaluation orchestration tests."""

    dataset = [
        {
            "query": "Why did job A fail?",
            "relevant_document_ids": ["doc_1", "doc_2"],
        },
        {
            "query": "Explain the data quality failure.",
            "relevant_document_ids": ["doc_3"],
        },
    ]

    def fake_retriever(query: str) -> list[dict[str, str]]:
        if "job A" in query:
            return [
                {"document_id": "doc_1"},
                {"document_id": "doc_4"},
            ]

        return [
            {"document_id": "doc_3"},
        ]

    retrieval_result = evaluate_retrieval_dataset(
        dataset,
        fake_retriever,
        k=2,
    )

    assert retrieval_result["dataset_size"] == 2
    assert retrieval_result["evaluated_queries"] == 2
    assert retrieval_result["failed_queries"] == 0
    assert retrieval_result["summary"]["precision@2"] == 0.75
    assert retrieval_result["summary"]["recall@2"] == 0.75
    assert retrieval_result["summary"]["mrr"] == 1.0

    def fake_agent(query: str) -> dict[str, Any]:
        if "job A" in query:
            return {
                "status": "success",
                "answer": "The job failed because of a task error.",
                "sources": [
                    {"document_id": "doc_1", "source": "runbook.md"}
                ],
            }

        return {
            "status": "insufficient_context",
            "answer": "There is not enough retrieved information.",
            "sources": [],
        }

    agent_result = evaluate_agent_dataset(
        dataset,
        fake_agent,
    )

    assert agent_result["dataset_size"] == 2
    assert agent_result["evaluated_queries"] == 2
    assert agent_result["execution_errors"] == 0
    assert agent_result["summary"]["successful_responses"] == 1
    assert agent_result["summary"]["insufficient_context_responses"] == 1
    assert agent_result["summary"]["success_rate"] == 0.5
    assert agent_result["summary"]["source_coverage_rate"] == 0.5

    # Test retrieval failure isolation.
    def failing_retriever(query: str) -> list[str]:
        if "job A" in query:
            raise RuntimeError("Simulated retrieval failure")

        return ["doc_3"]

    failure_result = evaluate_retrieval_dataset(
        dataset,
        failing_retriever,
        k=2,
    )

    assert failure_result["evaluated_queries"] == 1
    assert failure_result["failed_queries"] == 1

    # Test empty dataset.
    empty_result = evaluate_retrieval_dataset(
        [],
        fake_retriever,
    )

    assert empty_result["dataset_size"] == 0
    assert empty_result["evaluated_queries"] == 0

    print("All evaluation orchestration self-tests passed.")


if __name__ == "__main__":
    run_self_tests()
