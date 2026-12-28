
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SourceReference:
    """Represents a knowledge source used in an answer."""

    document_id: str
    source: str
    document_type: str = "unknown"
    chunk_id: str | None = None


@dataclass
class AgentResponse:
    """Standard structured response from PipelineGuard AI."""

    status: str
    answer: str
    sources: list[SourceReference] = field(default_factory=list)
    confidence: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in {"success", "error", "insufficient_context"}:
            raise ValueError("Invalid response status.")

        if not isinstance(self.answer, str):
            raise ValueError("Answer must be a string.")

        if self.confidence is not None:
            if (
                isinstance(self.confidence, bool)
                or not isinstance(self.confidence, (int, float))
                or not 0.0 <= self.confidence <= 1.0
            ):
                raise ValueError(
                    "Confidence must be a number between 0 and 1."
                )

        if not isinstance(self.sources, list):
            raise ValueError("Sources must be a list.")

        if not all(
            isinstance(source, SourceReference)
            for source in self.sources
        ):
            raise ValueError(
                "Each source must be a SourceReference."
            )

        if not isinstance(self.metadata, dict):
            raise ValueError("Metadata must be a dictionary.")

    def to_dict(self) -> dict[str, Any]:
        """Convert the response into a dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentResponse":
        """Create an AgentResponse from a dictionary."""

        if not isinstance(data, dict):
            raise ValueError("Response data must be a dictionary.")

        response_data = data.copy()

        sources = response_data.get("sources", [])

        if not isinstance(sources, list):
            raise ValueError("Sources must be a list.")

        response_data["sources"] = [
            SourceReference(**source)
            if isinstance(source, dict)
            else source
            for source in sources
        ]

        return cls(**response_data)


def create_success_response(
    answer: str,
    sources: list[SourceReference] | None = None,
    confidence: float | None = None,
    metadata: dict[str, Any] | None = None,
) -> AgentResponse:
    """Create a successful chatbot response."""

    return AgentResponse(
        status="success",
        answer=answer,
        sources=sources or [],
        confidence=confidence,
        metadata=metadata or {},
    )


def create_error_response(
    answer: str,
    metadata: dict[str, Any] | None = None,
) -> AgentResponse:
    """Create an error chatbot response."""

    return AgentResponse(
        status="error",
        answer=answer,
        metadata=metadata or {},
    )


def create_insufficient_context_response(
    answer: str,
    sources: list[SourceReference] | None = None,
) -> AgentResponse:
    """Create a response when retrieved knowledge is insufficient."""

    return AgentResponse(
        status="insufficient_context",
        answer=answer,
        sources=sources or [],
    )
