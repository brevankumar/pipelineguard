
from typing import Any

from pipelineguard.retrieval.retriever import retrieve_chunks
from pipelineguard.retrieval.rag_generation import (
    generate_rag_answer,
)
from pipelineguard.retrieval.embeddings import (
    DEFAULT_OLLAMA_EMBEDDING_MODEL,
)


def ask_pipelineguard(
    question: str,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    Retrieve relevant knowledge from SQLite and generate
    an answer using the local Ollama chat model.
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

    question = question.strip()

    # Step 1: Retrieve relevant chunks from SQLite.
    retrieved_chunks = retrieve_chunks(
        query=question,
        provider="ollama",
        top_k=top_k,
        embedding_model=DEFAULT_OLLAMA_EMBEDDING_MODEL,
    )

    # Step 2: Generate an answer using retrieved context.
    result = generate_rag_answer(
        question=question,
        retrieved_chunks=retrieved_chunks,
    )

    # Step 3: Add retrieval information.
    result["retrieved_chunks"] = len(retrieved_chunks)

    return result
