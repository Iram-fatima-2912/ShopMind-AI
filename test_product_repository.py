
from database.connection import SessionLocal
from database.repositories.product_repository import ProductRepository


def run_test():

    db = SessionLocal()
    repository = ProductRepository(db)

    test_product_id = "TEST-SHOPMIND-001"

    platforms = ["Amazon India", "Flipkart"]

    try:
        # Clean up previous incomplete tests.
        for source in platforms:
            existing = repository.get_by_product_id(
                test_product_id,
                source
            )

            if existing:
                repository.delete(test_product_id, source)

        # --------------------------------------------------
        # 1. CREATE SAME PRODUCT ID ON TWO PLATFORMS
        # --------------------------------------------------

        for source in platforms:

            product = repository.create({
                "product_id": test_product_id,
                "name": f"ShopMind Test Laptop - {source}",
                "brand": "Dell",
                "description": "Temporary repository test product",
                "category": "Laptop",
                "price": 65000,
                "original_price": 70000,
                "currency": "INR",
                "product_url": "https://example.com/test-product",
                "source": source,
                "specifications": {
                    "RAM": "16GB",
                    "Storage": "512GB SSD"
                },
                "availability": True,
                "rating": 4.5,
                "review_count": 100,
                "seller_name": "Test Seller"
            })

            print("CREATE:", product.source, product.name)

        assert repository.count() == 2

        # --------------------------------------------------
        # 2. READ EACH PLATFORM INDEPENDENTLY
        # --------------------------------------------------

        amazon = repository.get_by_product_id(
            test_product_id,
            "Amazon India"
        )

        flipkart = repository.get_by_product_id(
            test_product_id,
            "Flipkart"
        )

        assert amazon is not None
        assert flipkart is not None

        print("READ: Both platform records found")

        # --------------------------------------------------
        # 3. SEARCH
        # --------------------------------------------------

        results = repository.search("ShopMind Test Laptop")

        assert len(results) == 2

        print("SEARCH: Passed")

        # --------------------------------------------------
        # 4. UPDATE AMAZON ONLY
        # --------------------------------------------------

        updated = repository.update(
            test_product_id,
            "Amazon India",
            {"price": 60000}
        )

        assert float(updated.price) == 60000.0

        assert float(flipkart.price) == 65000.0

        print("UPDATE: Amazon updated independently")

        # --------------------------------------------------
        # 5. DEACTIVATE FLIPKART ONLY
        # --------------------------------------------------

        success = repository.deactivate(
            test_product_id,
            "Flipkart"
        )

        assert success is True
        assert repository.count() == 1

        print("DEACTIVATE: Flipkart only")

        # --------------------------------------------------
        # 6. DELETE BOTH RECORDS
        # --------------------------------------------------

        for source in platforms:

            success = repository.delete(
                test_product_id,
                source
            )

            assert success is True

        assert repository.count(active_only=False) == 0

        print("DELETE: Both test records removed")

        print("\nALL PRODUCT REPOSITORY TESTS PASSED!")

    finally:
        # Safety cleanup if an assertion fails.
        for source in platforms:
            existing = repository.get_by_product_id(
                test_product_id,
                source
            )

            if existing:
                repository.delete(test_product_id, source)

        db.close()


if __name__ == "__main__":
    run_test()
