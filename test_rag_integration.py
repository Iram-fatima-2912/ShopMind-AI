
import asyncio

from database.connection import SessionLocal, create_tables
from database.repositories.product_repository import ProductRepository
from models.product import ProductSource
from models.shopping_requirements import (
    ShoppingRequirements,
    ProductCategory,
    SpecificationRequirement
)
from modules.product_search import ProductSearchEngine
from rag.vector_store import ProductVectorStore
from test_search_pipeline import MockProviderRegistry


TEST_PRODUCT_IDS = ["LAP001", "LAP002", "LAP003"]
SOURCE = ProductSource.AMAZON.value


def cleanup():

    # Remove test vectors from ChromaDB.
    vector_store = ProductVectorStore()

    for product_id in TEST_PRODUCT_IDS:
        vector_store.delete_product(SOURCE, product_id)

    # Remove test products from SQLite.
    db = SessionLocal()

    try:
        repository = ProductRepository(db)

        for product_id in TEST_PRODUCT_IDS:
            repository.delete(product_id, SOURCE)

    finally:
        db.close()


async def run_test():

    create_tables()
    cleanup()

    vector_store = ProductVectorStore()

    engine = ProductSearchEngine(
        registry=MockProviderRegistry(),
        db_session_factory=SessionLocal
    )

    requirements = ShoppingRequirements(
        original_query="Laptop under 80000 with at least 16GB RAM",
        category=ProductCategory.LAPTOP,
        max_budget=80000,
        required_specifications=[
            SpecificationRequirement(
                name="RAM",
                value="16GB",
                comparison="minimum",
                importance="required"
            )
        ]
    )

    from models.product import ProductSearchRequest

    request = ProductSearchRequest(
        query="Laptop under 80000 with at least 16GB RAM",
        max_price=80000,
        sources=[ProductSource.AMAZON],
        limit=10,
        requirements=requirements
    )

    try:

        # STEP 1: SEARCH AND AUTOMATIC INDEXING
        first_response = await engine.search(request)

        print("\n========== SEARCH AND INDEXING ==========")
        print("Database saved:", first_response.database_saved)
        print("Vector indexed:", first_response.vector_indexed)
        print("Persistence error:", first_response.persistence_error)
        print("Vector error:", first_response.vector_error)

        assert first_response.database_saved == 3
        assert first_response.vector_indexed == 3
        assert first_response.persistence_error is None
        assert first_response.vector_error is None
        assert first_response.total_results == 1

        print("SQLITE AND CHROMADB INDEXING PASSED")

        # STEP 1B: HYBRID RECOMMENDATION SCORING
        print("\n========== HYBRID RECOMMENDATION SCORING ==========")

        assert first_response.semantic_enabled is True

        recommendation_summary = (
            engine.recommendation_engine.last_recommendation_summary
        )

        assert recommendation_summary["semantic_enabled"] is True

        assert first_response.products, (
            "Expected at least one recommended product"
        )

        recommended_product = first_response.products[0]

        product_key = (
            f"{recommended_product.source.value}:"
            f"{recommended_product.product_id}"
        )

        score_details = recommendation_summary[
            "score_breakdown"
        ][product_key]

        assert score_details["semantic_score"] is not None
        assert score_details["semantic_points"] > 0

        print("Semantic search enabled:", first_response.semantic_enabled)
        print("Recommended product:", recommended_product.name)
        print("Semantic score:", score_details["semantic_score"])
        print("Semantic points:", score_details["semantic_points"])
        print("Traditional score:", score_details["legacy_score"])
        print("Final hybrid score:", score_details["total_score"])

        print("HYBRID RECOMMENDATION SCORING PASSED")

        # STEP 2: SEMANTIC RETRIEVAL
        print("\n========== SEMANTIC SEARCH ==========")

        query = "Laptop for multitasking with 16GB RAM"

        results = vector_store.search(query, limit=3)

        for result in results:
            metadata = result["metadata"]

            print(
                metadata["name"],
                "| RAM:", result["document"],
                "| Distance:", round(result["distance"], 4)
            )

        retrieved_ids = [
            result["metadata"]["product_id"]
            for result in results
        ]

        assert "LAP001" in retrieved_ids

        print("SEMANTIC RETRIEVAL PASSED")

        # STEP 3: DUPLICATE PREVENTION
        second_response = await engine.search(request)

        stored = vector_store.collection.get(
            ids=[
                f"{SOURCE}:{product_id}"
                for product_id in TEST_PRODUCT_IDS
            ]
        )

        assert len(stored["ids"]) == 3
        assert second_response.vector_indexed == 3

        print("\nDUPLICATE PREVENTION PASSED")
        print("Vector records:", len(stored["ids"]))

        print("\nALL RAG INTEGRATION TESTS PASSED!")

    finally:
        cleanup()


if __name__ == "__main__":
    asyncio.run(run_test())
