
from decimal import Decimal

from database.connection import SessionLocal
from database.repositories.product_repository import ProductRepository
from models.product import Product, ProductSource


def run_test():

    db = SessionLocal()
    repository = ProductRepository(db)

    product_id = "UPSERT-TEST-001"
    source = ProductSource.AMAZON

    try:
        # Clean up any previous incomplete test.
        existing = repository.get_by_product_id(
            product_id,
            source.value
        )

        if existing:
            repository.delete(product_id, source.value)

        # --------------------------------------------------
        # 1. CREATE PRODUCT OBJECT
        # --------------------------------------------------

        product = Product(
            product_id=product_id,
            name="ShopMind Upsert Test Laptop",
            brand="Dell",
            description="Temporary upsert test",
            category="Laptop",
            price=Decimal("65000"),
            original_price=Decimal("70000"),
            currency="INR",
            product_url="https://example.com/test",
            source=source,
            specifications={
                "RAM": "16GB",
                "Storage": "512GB SSD"
            },
            availability=True,
            rating=4.5,
            review_count=100,
            seller_name="Test Seller"
        )

        # --------------------------------------------------
        # 2. FIRST UPSERT - INSERT
        # --------------------------------------------------

        saved = repository.upsert(product)

        assert saved.name == "ShopMind Upsert Test Laptop"

        print("FIRST UPSERT: Product inserted")

        # --------------------------------------------------
        # 3. SECOND UPSERT - UPDATE
        # --------------------------------------------------

        updated_product = product.model_copy(
            update={
                "price": Decimal("60000"),
                "availability": False
            }
        )

        updated = repository.upsert(updated_product)

        assert float(updated.price) == 60000.0
        assert updated.availability is False

        print("SECOND UPSERT: Existing product updated")

        # --------------------------------------------------
        # 4. VERIFY NO DUPLICATE RECORD
        # --------------------------------------------------

        assert repository.count() == 1

        print("DUPLICATE CHECK: Only one record exists")

        # --------------------------------------------------
        # 5. VERIFY PLATFORM IDENTITY
        # --------------------------------------------------

        fetched = repository.get_by_product_id(
            product_id,
            source.value
        )

        assert fetched is not None
        assert float(fetched.price) == 60000.0

        print("READ CHECK: Updated record retrieved")

        print("\nALL PRODUCT UPSERT TESTS PASSED!")

    finally:
        existing = repository.get_by_product_id(
            product_id,
            source.value
        )

        if existing:
            repository.delete(product_id, source.value)

        db.close()


if __name__ == "__main__":
    run_test()
