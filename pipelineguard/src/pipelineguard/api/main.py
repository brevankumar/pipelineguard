
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pipelineguard.retrieval.rag_pipeline import ask_pipelineguard


app = FastAPI(
    title="PipelineGuard API",
    description="AI-powered data observability and knowledge assistant.",
    version="1.0.0",
)


# Allow the React development server to communicate with FastAPI.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


@app.get("/")
def root():
    return {
        "application": "PipelineGuard API",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "pipelineguard-api",
    }


@app.post("/api/v1/chat", response_model=ChatResponse)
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
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="PipelineGuard could not process the request.",
        ) from error
