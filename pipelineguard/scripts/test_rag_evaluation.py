
from pathlib import Path
import json

from pipelineguard.evaluation.evaluate import (
    evaluate_retrieval_dataset,
    evaluate_agent_dataset,
)

from pipelineguard.retrieval.retriever import retrieve_chunks
from pipelineguard.retrieval.rag_pipeline import ask_pipelineguard
from pipelineguard.retrieval.embeddings import (
    DEFAULT_OLLAMA_EMBEDDING_MODEL,
)


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

TOP_K = 5

OUTPUT_DIR = Path("resources/evaluation")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Evaluation dataset
# ---------------------------------------------------------

EVALUATION_DATASET = [
    {
        "query": "Explain the PipelineGuard architecture.",
        "relevant_document_ids": [],
    },
    {
        "query": (
            "How does Unity Catalog manage storage credentials "
            "and external locations?"
        ),
        "relevant_document_ids": [],
    },
    {
        "query": "How does Delta Lake support data pipelines?",
        "relevant_document_ids": [],
    },
    {
        "query": "How can I troubleshoot a failed Databricks job?",
        "relevant_document_ids": [],
    },
]


# ---------------------------------------------------------
# Local RAG retrieval function
# ---------------------------------------------------------

def pipelineguard_retriever(query: str):
    return retrieve_chunks(
        query=query,
        provider="ollama",
        top_k=TOP_K,
        embedding_model=DEFAULT_OLLAMA_EMBEDDING_MODEL,
    )


# ---------------------------------------------------------
# Local RAG agent function
# ---------------------------------------------------------

def pipelineguard_agent(query: str):
    result = ask_pipelineguard(
        question=query,
        top_k=TOP_K,
    )

    # Adapt the RAG pipeline output to the evaluator's
    # expected AgentResponse dictionary structure.
    answer = result.get("answer", "")
    sources = result.get("sources", [])

    status = (
        "success"
        if answer.strip()
        else "insufficient_context"
    )

    return {
        "status": status,
        "answer": answer,
        "sources": sources,
    }


# ---------------------------------------------------------
# Save evaluation results
# ---------------------------------------------------------

def save_results(filename: str, results: dict):
    output_path = OUTPUT_DIR / filename

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print(f"Results saved to: {output_path}")


# ---------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------

def main():

    print("\n" + "=" * 70)
    print("          PIPELINEGUARD RAG EVALUATION")
    print("=" * 70)

    print(f"Embedding Model : {DEFAULT_OLLAMA_EMBEDDING_MODEL}")
    print("Chat Model      : qwen2.5:0.5b")
    print("Vector Store    : SQLite")
    print(f"Top K           : {TOP_K}")

    # -----------------------------------------------------
    # Retrieval evaluation
    # -----------------------------------------------------

    print("\n" + "=" * 70)
    print("                 RETRIEVAL EVALUATION")
    print("=" * 70)

    # IMPORTANT:
    # Empty relevant_document_ids are placeholders.
    # Replace them with manually verified document IDs
    # before interpreting Precision@K, Recall@K, or MRR.

    if any(
        not record["relevant_document_ids"]
        for record in EVALUATION_DATASET
    ):
        print(
            "\nRetrieval metrics skipped: "
            "the evaluation dataset needs verified relevant document IDs."
        )
    else:
        retrieval_results = evaluate_retrieval_dataset(
            dataset=EVALUATION_DATASET,
            retrieve_fn=pipelineguard_retriever,
            k=TOP_K,
        )

        print("\nRETRIEVAL SUMMARY:")
        print(json.dumps(
            retrieval_results["summary"],
            indent=4,
        ))

        print(
            f"Evaluated Queries : "
            f"{retrieval_results['evaluated_queries']}"
        )
        print(
            f"Failed Queries    : "
            f"{retrieval_results['failed_queries']}"
        )

        save_results(
            "retrieval_evaluation.json",
            retrieval_results,
        )

    # -----------------------------------------------------
    # Agent evaluation
    # -----------------------------------------------------

    print("\n" + "=" * 70)
    print("                  AGENT EVALUATION")
    print("=" * 70)

    agent_results = evaluate_agent_dataset(
        dataset=EVALUATION_DATASET,
        agent_fn=pipelineguard_agent,
    )

    print("\nAGENT SUMMARY:")
    print(json.dumps(
        agent_results["summary"],
        indent=4,
    ))

    print(
        f"Evaluated Queries : "
        f"{agent_results['evaluated_queries']}"
    )
    print(
        f"Execution Errors  : "
        f"{agent_results['execution_errors']}"
    )

    save_results(
        "agent_evaluation.json",
        agent_results,
    )

    print("\n" + "=" * 70)
    print("             PIPELINEGUARD EVALUATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
