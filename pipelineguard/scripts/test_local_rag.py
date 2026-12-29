
from pipelineguard.retrieval.rag_pipeline import (
    ask_pipelineguard,
)


def main():

    print("\n" + "=" * 55)
    print("          PIPELINEGUARD LOCAL RAG ASSISTANT")
    print("=" * 55)

    print("\nEmbedding Model : nomic-embed-text")
    print("Chat Model      : qwen2.5:0.5b")
    print("Vector Store    : SQLite")

    question = input(
        "\nEnter your question: "
    ).strip()

    if not question:
        print("\nError: Question cannot be empty.")
        return

    print("\n" + "-" * 55)
    print("Searching PipelineGuard knowledge base...")
    print("-" * 55)

    try:

        result = ask_pipelineguard(
            question=question,
            top_k=5,
        )

        print("\n" + "=" * 55)
        print("                    ANSWER")
        print("=" * 55)

        print(result["answer"])

        print("\n" + "=" * 55)
        print("               RETRIEVAL INFORMATION")
        print("=" * 55)

        print(
            f"Question          : {result['question']}"
        )

        print(
            f"Retrieved Chunks  : {result['retrieved_chunks']}"
        )

        print(
            f"Generation Model  : {result['model']}"
        )

        print("\n" + "=" * 55)
        print("                 SOURCE DOCUMENTS")
        print("=" * 55)

        if result["sources"]:

            for index, source in enumerate(
                result["sources"],
                start=1,
            ):
                print(f"{index}. {source}")

        else:
            print("No source documents found.")

        print("\n" + "=" * 55)
        print("             RAG EXECUTION COMPLETED")
        print("=" * 55)

    except Exception as error:

        print("\nRAG execution failed.")
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
