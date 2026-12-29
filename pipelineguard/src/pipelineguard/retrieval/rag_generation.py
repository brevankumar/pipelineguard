
from typing import Any

import ollama


DEFAULT_CHAT_MODEL = "qwen2.5:1.5b"



SYSTEM_PROMPT = """
You are PipelineGuard, a precise data engineering knowledge assistant.

Your task is to answer questions using ONLY the supplied context.

STRICT EVIDENCE RULES:

1. Never invent job IDs, run IDs, error codes, failure reasons,
   metrics, filenames, configurations or technical details.

2. Preserve the exact relationship between fields in each
   individual record.

3. Never combine the run ID from one record with the error
   code or failure reason from another record.

4. Treat each Silver record as an independent operational record.
   Extract its job_id, run_id, status, error_code and error_message
   only from that same record.

5. Treat Gold records as aggregated metrics.
   Do not interpret aggregate metrics as individual execution records.

6. Do not duplicate execution records in your answer.

7. If Gold reports six failures but only four individual failed
   executions are available in the supplied context, explicitly
   say that four examples were retrieved and two are not shown
   in the available context.

8. Never claim that retrieved examples represent the complete
   execution history unless the context proves completeness.

9. Mention a runbook or document only if its source is explicitly
   present in the supplied context.

10. If information is missing, say:
    "The supplied context does not contain this information."

ANSWER FORMAT:

- Job identification
- Aggregate execution metrics, when available
- Individual execution records
- Failure reasons
- Evidence limitations
- Relevant source names

Be concise, technically accurate and evidence-driven.

Do not ask the user to provide data that is already present
in the supplied context.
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
