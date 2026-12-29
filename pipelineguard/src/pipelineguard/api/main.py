
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pipelineguard.api.local_data import (
    get_incident_snapshot,
    get_monitoring_snapshot,
)
from pipelineguard.mcp.server import create_mcp_http_app
from pipelineguard.retrieval.local_vector_store import (
    list_document_summaries,
)
from pipelineguard.retrieval.rag_pipeline import (
    PipelineGuardServiceError,
    ask_pipelineguard,
)


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Question for the PipelineGuard AI assistant.",
    )
    top_k: int = Field(default=5, ge=1, le=20)


class RetrievalDetail(BaseModel):
    source: str
    similarity_score: float | None = None
    content: str = ""


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[str] = Field(default_factory=list)
    model: str
    retrieved_chunks: int
    retrieval_details: list[RetrievalDetail] = Field(
        default_factory=list
    )
    status: str
    tools_used: list[str] = Field(default_factory=list)
    tool_failures: list[str] = Field(default_factory=list)


def create_app() -> FastAPI:
    mcp_app = create_mcp_http_app()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        async with mcp_app.router.lifespan_context(mcp_app):
            yield

    application = FastAPI(
        title="PipelineGuard API",
        description="AI-powered data observability and knowledge assistant.",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.mount("/mcp", mcp_app)

    @application.get("/")
    def root():
        return {
            "application": "PipelineGuard API",
            "status": "running",
            "version": "1.0.0",
        }

    @application.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "service": "pipelineguard-api",
        }

    @application.get("/api/v1/knowledge-base")
    def knowledge_base():
        documents = list_document_summaries()
        return {
            "data_source": "Local SQLite knowledge index",
            "documents": documents,
            "total_documents": len(documents),
            "total_chunks": sum(
                document["chunk_count"] for document in documents
            ),
        }

    @application.get("/api/v1/monitoring")
    def monitoring():
        try:
            return get_monitoring_snapshot()
        except FileNotFoundError as error:
            raise HTTPException(
                status_code=503,
                detail=str(error),
            ) from error

    @application.get("/api/v1/incidents")
    def incidents():
        try:
            return get_incident_snapshot()
        except FileNotFoundError as error:
            raise HTTPException(
                status_code=503,
                detail=str(error),
            ) from error

    @application.post("/api/v1/chat", response_model=ChatResponse)
    def chat(request: ChatRequest):
        try:
            result: dict[str, Any] = ask_pipelineguard(
                question=request.question.strip(),
                top_k=request.top_k,
            )

            return ChatResponse(
                question=result.get("question", request.question),
                answer=result.get("answer", ""),
                sources=result.get("sources", []),
                model=result.get("model", "unknown"),
                retrieved_chunks=result.get("retrieved_chunks", 0),
                retrieval_details=result.get("retrieval_details", []),
                status=result.get("status", "success"),
                tools_used=result.get("tools_used", []),
                tool_failures=result.get("tool_failures", []),
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            ) from error

        except PipelineGuardServiceError as error:
            raise HTTPException(
                status_code=503,
                detail=str(error),
            ) from error

    return application


app = create_app()
