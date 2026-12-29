
"""Execution tracing for PipelineGuard.

Provides lightweight local tracing for:
- Agent requests
- Retrieval operations
- LLM calls
- Tool execution
- Errors and latency

Uses only the Python standard library.

Run built-in self-tests:
    python -m pipelineguard.evaluation.tracing
"""

import json
import time
import uuid

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def _utc_now() -> str:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _validate_name(value: str, field_name: str) -> None:
    """Validate trace and span names."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")


def _validate_metadata(metadata: dict[str, Any]) -> None:
    """Validate metadata."""
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dictionary.")

    try:
        json.dumps(metadata)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "metadata must contain JSON-serializable values."
        ) from exc


# -------------------------------------------------------------------
# Span
# -------------------------------------------------------------------

@dataclass
class TraceSpan:
    """Represents one operation within a trace."""

    span_id: str
    name: str
    operation: str
    started_at: str
    ended_at: str | None = None
    duration_ms: float | None = None
    status: str = "running"
    input_data: dict[str, Any] = field(default_factory=dict)
    output_data: dict[str, Any] = field(default_factory=dict)
    error: dict[str, str] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def finish(
        self,
        status: str = "success",
        output_data: dict[str, Any] | None = None,
        error: Exception | None = None,
    ) -> None:
        """Finish the span and record its result."""
        if self.status != "running":
            raise RuntimeError("Span has already been finished.")

        if status not in {"success", "error"}:
            raise ValueError("Span status must be success or error.")

        if output_data is not None:
            _validate_metadata(output_data)
            self.output_data = output_data

        if error is not None:
            self.error = {
                "type": type(error).__name__,
                "message": str(error),
            }
            status = "error"

        self.ended_at = _utc_now()
        self.duration_ms = round(
            (time.perf_counter() - self._start_time) * 1000,
            3,
        )
        self.status = status

    # Internal timing value. Not included in serialized output.
    _start_time: float = field(
        default_factory=time.perf_counter,
        repr=False,
        compare=False,
    )


# -------------------------------------------------------------------
# Trace
# -------------------------------------------------------------------

@dataclass
class Trace:
    """Represents one complete PipelineGuard request."""

    trace_id: str
    query: str
    started_at: str
    ended_at: str | None = None
    duration_ms: float | None = None
    status: str = "running"
    spans: list[TraceSpan] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    _start_time: float = field(
        default_factory=time.perf_counter,
        repr=False,
        compare=False,
    )

    def add_span(self, span: TraceSpan) -> None:
        """Add a span to the trace."""
        if self.status != "running":
            raise RuntimeError("Cannot add spans to a completed trace.")

        if not isinstance(span, TraceSpan):
            raise TypeError("span must be a TraceSpan instance.")

        self.spans.append(span)

    def finish(self, status: str | None = None) -> None:
        """Finish the complete trace."""
        if self.status != "running":
            raise RuntimeError("Trace has already been finished.")

        if status is None:
            status = (
                "error"
                if any(span.status == "error" for span in self.spans)
                else "success"
            )

        if status not in {"success", "error"}:
            raise ValueError("Trace status must be success or error.")

        self.ended_at = _utc_now()
        self.duration_ms = round(
            (time.perf_counter() - self._start_time) * 1000,
            3,
        )
        self.status = status

    def to_dict(self) -> dict[str, Any]:
        """Convert trace into JSON-compatible dictionary."""
        return {
            "trace_id": self.trace_id,
            "query": self.query,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "spans": [
                {
                    "span_id": span.span_id,
                    "name": span.name,
                    "operation": span.operation,
                    "started_at": span.started_at,
                    "ended_at": span.ended_at,
                    "duration_ms": span.duration_ms,
                    "status": span.status,
                    "input_data": span.input_data,
                    "output_data": span.output_data,
                    "error": span.error,
                    "metadata": span.metadata,
                }
                for span in self.spans
            ],
            "metadata": self.metadata,
        }


# -------------------------------------------------------------------
# Trace manager
# -------------------------------------------------------------------

class TraceManager:
    """Manage PipelineGuard execution traces."""

    def __init__(self) -> None:
        self._traces: dict[str, Trace] = {}
        self._lock = RLock()

    def start_trace(
        self,
        query: str,
        metadata: dict[str, Any] | None = None,
    ) -> Trace:
        """Start a new trace."""
        _validate_name(query, "query")

        metadata = metadata or {}
        _validate_metadata(metadata)

        trace = Trace(
            trace_id=str(uuid.uuid4()),
            query=query,
            started_at=_utc_now(),
            metadata=dict(metadata),
        )

        with self._lock:
            self._traces[trace.trace_id] = trace

        return trace

    def start_span(
        self,
        trace_id: str,
        name: str,
        operation: str,
        input_data: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> TraceSpan:
        """Start a span inside an existing trace."""
        _validate_name(name, "name")
        _validate_name(operation, "operation")

        input_data = input_data or {}
        metadata = metadata or {}

        _validate_metadata(input_data)
        _validate_metadata(metadata)

        with self._lock:
            trace = self._traces.get(trace_id)

            if trace is None:
                raise KeyError(f"Trace not found: {trace_id}")

            span = TraceSpan(
                span_id=str(uuid.uuid4()),
                name=name,
                operation=operation,
                started_at=_utc_now(),
                input_data=dict(input_data),
                metadata=dict(metadata),
            )

            trace.add_span(span)

        return span

    def finish_trace(
        self,
        trace_id: str,
        status: str | None = None,
    ) -> Trace:
        """Finish an existing trace."""
        with self._lock:
            trace = self._traces.get(trace_id)

            if trace is None:
                raise KeyError(f"Trace not found: {trace_id}")

            trace.finish(status)

            return trace

    def get_trace(self, trace_id: str) -> Trace:
        """Retrieve a trace by ID."""
        with self._lock:
            trace = self._traces.get(trace_id)

            if trace is None:
                raise KeyError(f"Trace not found: {trace_id}")

            return trace

    def list_traces(self) -> list[dict[str, Any]]:
        """Return all stored traces."""
        with self._lock:
            return [
                trace.to_dict()
                for trace in self._traces.values()
            ]

    def export_trace(
        self,
        trace_id: str,
        file_path: str | Path,
    ) -> Path:
        """Export a trace as JSON."""
        trace = self.get_trace(trace_id)
        path = Path(file_path)

        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                trace.to_dict(),
                file,
                indent=4,
                ensure_ascii=False,
            )

        return path

    @contextmanager
    def span(
        self,
        trace_id: str,
        name: str,
        operation: str,
        input_data: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        """Context manager that automatically finishes a span."""
        current_span = self.start_span(
            trace_id=trace_id,
            name=name,
            operation=operation,
            input_data=input_data,
            metadata=metadata,
        )

        try:
            yield current_span

        except Exception as exc:
            current_span.finish(
                status="error",
                error=exc,
            )
            raise

        else:
            if current_span.status == "running":
                current_span.finish()


# -------------------------------------------------------------------
# Built-in self-tests
# -------------------------------------------------------------------

def run_self_tests() -> None:
    """Run tracing tests without external dependencies."""

    manager = TraceManager()

    # Start trace.
    trace = manager.start_trace(
        query="Why did the Databricks job fail?",
        metadata={"provider": "ollama"},
    )

    assert trace.status == "running"
    assert trace.query == "Why did the Databricks job fail?"

    # Successful retrieval span.
    with manager.span(
        trace.trace_id,
        name="Knowledge retrieval",
        operation="retrieval",
        input_data={"query": "job failure"},
    ) as span:
        span.output_data = {
            "retrieved_document_ids": ["doc_1", "doc_2"]
        }

    assert span.status == "success"
    assert span.duration_ms is not None

    # Successful LLM span.
    with manager.span(
        trace.trace_id,
        name="LLM generation",
        operation="llm",
        metadata={
            "provider": "ollama",
            "model": "qwen2.5:0.5b",
        },
    ) as llm_span:
        llm_span.output_data = {
            "response_generated": True
        }

    assert llm_span.status == "success"

    # Failed tool span.
    try:
        with manager.span(
            trace.trace_id,
            name="Get job runs",
            operation="tool",
        ):
            raise RuntimeError("Simulated tool failure")

    except RuntimeError:
        pass

    failed_span = trace.spans[-1]

    assert failed_span.status == "error"
    assert failed_span.error["type"] == "RuntimeError"

    # Finish trace.
    manager.finish_trace(trace.trace_id)

    assert trace.status == "error"
    assert trace.duration_ms is not None

    # Export representation.
    exported = trace.to_dict()

    assert exported["trace_id"] == trace.trace_id
    assert len(exported["spans"]) == 3

    # JSON serialization.
    json.dumps(exported)

    # Unknown trace.
    try:
        manager.get_trace("unknown-trace")
    except KeyError:
        pass
    else:
        raise AssertionError("Unknown trace should raise KeyError.")

    print("All tracing self-tests passed.")


if __name__ == "__main__":
    run_self_tests()
