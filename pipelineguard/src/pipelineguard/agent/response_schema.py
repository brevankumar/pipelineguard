
from dataclasses import asdict, dataclass, field
from typing import Any


# =========================================================
# RESPONSE SOURCE REFERENCE
# =========================================================

@dataclass
class SourceReference:
    """Represents a knowledge source used in an answer."""

    document_id: str
    source: str
    document_type: str = "unknown"
    chunk_id: str | None = None


# =========================================================
# AGENT RESPONSE
# =========================================================

@dataclass
class AgentResponse:
    """Standard structured response from PipelineGuard AI."""

    status: str
    answer: str
    sources: list[SourceReference] = field(default_factory=list)
    confidence: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate the response fields after initialization."""

        self._validate_status()
        self._validate_answer()
        self._validate_confidence()
        self._validate_sources()
        self._validate_metadata()

    def _validate_status(self) -> None:
        """Validate the response status."""

        valid_statuses = {
            "success",
            "error",
            "insufficient_context",
        }

        if self.status not in valid_statuses:
            raise ValueError("Invalid response status.")

    def _validate_answer(self) -> None:
        """Validate the response answer."""

        if not isinstance(self.answer, str):
            raise ValueError("Answer must be a string.")

    def _validate_confidence(self) -> None:
        """Validate the confidence score."""

        if self.confidence is None:
            return

        if (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not 0.0 <= self.confidence <= 1.0
        ):
            raise ValueError(
                "Confidence must be a number between 0 and 1."
            )

    def _validate_sources(self) -> None:
        """Validate source references."""

        if not isinstance(self.sources, list):
            raise ValueError("Sources must be a list.")

        if not all(
            isinstance(source, SourceReference)
            for source in self.sources
        ):
            raise ValueError(
                "Each source must be a SourceReference."
            )

    def _validate_metadata(self) -> None:
        """Validate response metadata."""

        if not isinstance(self.metadata, dict):
            raise ValueError("Metadata must be a dictionary.")

    def to_dict(self) -> dict[str, Any]:
        """Convert the response into a dictionary."""

        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentResponse":
        """Create an AgentResponse from a dictionary."""

        if not isinstance(data, dict):
            raise ValueError(
                "Response data must be a dictionary."
            )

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


# =========================================================
# RESPONSE FACTORY FUNCTIONS
# =========================================================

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
        sources=sources if sources is not None else [],
        confidence=confidence,
        metadata=metadata if metadata is not None else {},
    )


def create_error_response(
    answer: str,
    metadata: dict[str, Any] | None = None,
) -> AgentResponse:
    """Create an error chatbot response."""

    return AgentResponse(
        status="error",
        answer=answer,
        metadata=metadata if metadata is not None else {},
    )


def create_insufficient_context_response(
    answer: str,
    sources: list[SourceReference] | None = None,
) -> AgentResponse:
    """Create a response when retrieved knowledge is insufficient."""

    return AgentResponse(
        status="insufficient_context",
        answer=answer,
        sources=sources if sources is not None else [],
    )
