
from typing import Any

import ollama


DEFAULT_CHAT_MODEL = "qwen2.5:0.5b"


SYSTEM_PROMPT = """
You are PipelineGuard, a data engineering knowledge assistant.

Answer questions using only the supplied PipelineGuard context.

Rules:
1. Do not invent configurations, commands, or technical details.
2. If the context does not contain enough information, say so.
3. Explain technical concepts step by step.
4. Include relevant source filenames when possible.
5. Keep answers clear and technically accurate.
"""


def generate_rag_answer(
    question: str,
    retrieved_chunks: list[dict[str, Any]],
    model: str = DEFAULT_CHAT_MODEL,
) -> dict[str, Any]:

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(retrieved_chunks, list):
        raise ValueError("retrieved_chunks must be a list.")

    question = question.strip()

    if not retrieved_chunks:
        return {
            "question": question,
            "answer": (
                "I could not find relevant information in the "
                "PipelineGuard knowledge base to answer this question."
            ),
            "sources": [],
            "model": model,
        }

    context_parts = []
    sources = []

    for chunk in retrieved_chunks:
        source = chunk.get("source", "Unknown source")
        content = chunk.get("content", "")

        if not isinstance(content, str) or not content.strip():
            continue

        context_parts.append(
            f"Source: {source}\n"
            f"Content:\n{content}"
        )

        if source not in sources:
            sources.append(source)

    if not context_parts:
        return {
            "question": question,
            "answer": (
                "Retrieved chunks did not contain usable text."
            ),
            "sources": [],
            "model": model,
        }

    context = "\n\n".join(context_parts)

    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Context:\n{context}\n\n"
                    f"Question:\n{question}"
                ),
            },
        ],
    )

    answer = response["message"]["content"]

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "model": model,
    }
