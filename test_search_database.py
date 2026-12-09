
import asyncio

from database.connection import SessionLocal, create_tables
from database.repositories.product_repository import ProductRepository
from integrations.registry import ProviderRegistry
from models.product import ProductSearchRequest, ProductSource
from models.shopping_requirements import (
    ShoppingRequirements,
    ProductCategory,
    SpecificationRequirement
)
from modules.product_search import ProductSearchEngine
from test_search_pipeline import MockProviderRegistry


TEST_PRODUCT_IDS = ["LAP001", "LAP002", "LAP003"]


def clean_test_products():
    db = SessionLocal()
    try:
        repository = ProductRepository(db)

        for product_id in TEST_PRODUCT_IDS:
            repository.delete(product_id, ProductSource.AMAZON.value)
    finally:
        db.close()


async def run_test():

    create_tables()
    clean_test_products()

    registry = MockProviderRegistry()

    engine = ProductSearchEngine(
        registry=registry,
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

    request = ProductSearchRequest(
        query="Laptop under 80000 with at least 16GB RAM",
        max_price=80000,
        sources=[ProductSource.AMAZON],
        limit=10,
        requirements=requirements
    )

    try:
        # FIRST SEARCH
        first_response = await engine.search(request)

        print("\nFIRST SEARCH")
        print("Recommended products:", first_response.total_results)
        print("Products saved:", first_response.database_saved)

        assert first_response.total_results == 1
        assert first_response.database_saved == 3
        assert first_response.products[0].product_id == "LAP001"

        # VERIFY DATABASE RECORDS
        db = SessionLocal()
        try:
            repository = ProductRepository(db)

            saved_products = [
                repository.get_by_product_id(
                    product_id,
                    ProductSource.AMAZON.value
                )
                for product_id in TEST_PRODUCT_IDS
            ]

            assert all(product is not None for product in saved_products)

            print("DATABASE CHECK: All 3 provider products saved")

        finally:
            db.close()

        # SECOND SEARCH: UPSERT SHOULD NOT CREATE DUPLICATES
        second_response = await engine.search(request)

        print("\nSECOND SEARCH")
        print("Products saved/updated:", second_response.database_saved)

        db = SessionLocal()
        try:
            repository = ProductRepository(db)

            saved_count = sum(
                1
                for product_id in TEST_PRODUCT_IDS
                if repository.get_by_product_id(
                    product_id,
                    ProductSource.AMAZON.value
                ) is not None
            )

            assert saved_count == 3

            print("DUPLICATE CHECK: Exactly 3 records exist")

        finally:
            db.close()

        assert second_response.total_results == 1
        assert second_response.database_saved == 3
        assert not first_response.persistence_error
        assert not second_response.persistence_error

        print("\nALL SEARCH-TO-DATABASE TESTS PASSED!")

    finally:
        clean_test_products()


if __name__ == "__main__":
    asyncio.run(run_test())
