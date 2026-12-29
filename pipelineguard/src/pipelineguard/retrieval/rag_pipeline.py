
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
    Retrieve relevant knowledge from Markdown, Silver and Gold
    vector records in SQLite and generate an answer using Ollama.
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

    # Step 1: Retrieve detailed operational records from Silver.
    silver_chunks = retrieve_chunks(
        query=question,
        provider="ollama",
        top_k=top_k,
        embedding_model=DEFAULT_OLLAMA_EMBEDDING_MODEL,
        filters={"layer": "silver"},
    )

    # Step 2: Retrieve aggregated metrics from Gold.
    gold_chunks = retrieve_chunks(
        query=question,
        provider="ollama",
        top_k=top_k,
        embedding_model=DEFAULT_OLLAMA_EMBEDDING_MODEL,
        filters={"layer": "gold"},
    )

    # Step 3: Retrieve existing technical documentation.
    markdown_chunks = retrieve_chunks(
        query=question,
        provider="ollama",
        top_k=top_k,
        embedding_model=DEFAULT_OLLAMA_EMBEDDING_MODEL,
        filters={"document_type": "markdown"},
    )

    # Step 4: Combine evidence from all three layers.
    retrieved_chunks = (
        silver_chunks
        + gold_chunks
        + markdown_chunks
    )

    # Step 5: Generate an answer using combined context.
    result = generate_rag_answer(
        question=question,
        retrieved_chunks=retrieved_chunks,
    )

    # Step 6: Add retrieval statistics.
    result["retrieved_chunks"] = len(retrieved_chunks)

    result["retrieval_stats"] = {
        "silver_chunks": len(silver_chunks),
        "gold_chunks": len(gold_chunks),
        "markdown_chunks": len(markdown_chunks),
        "total_chunks": len(retrieved_chunks),
    }

    return result
