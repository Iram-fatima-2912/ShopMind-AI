
from rag.rag_service import RAGService


def main():

    rag = RAGService()

    print("\n========== RAG DATABASE SYNCHRONIZATION ==========")

    sync_result = rag.sync_database()

    print("Synchronization:", sync_result)

    print("\n========== SEMANTIC SEARCH TEST ==========")

    queries = [
        "Laptop suitable for multitasking with high memory",
        "Gaming laptop with powerful specifications",
        "Computer with fast SSD storage"
    ]

    for query in queries:

        print(f"\nQuery: {query}")

        results = rag.semantic_search(query, limit=5)

        if not results:
            print("No indexed products found.")
            continue

        for result in results:

            metadata = result["metadata"]

            print(
                metadata["name"],
                "| Brand:", metadata["brand"],
                "| Source:", metadata["source"],
                "| Distance:", round(result["distance"], 4)
            )

    print("\nALL RAG TESTS COMPLETED!")


if __name__ == "__main__":
    main()
