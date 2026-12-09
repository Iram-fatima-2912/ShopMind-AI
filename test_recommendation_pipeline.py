
from decimal import Decimal

from models.product import Product, ProductSource
from models.shopping_requirements import (
    ShoppingRequirements,
    ProductCategory,
    SpecificationRequirement
)
from modules.recommendation_engine import RecommendationEngine


def run_test():

    requirements = ShoppingRequirements(
        original_query="Laptop under 80000 with 16GB RAM and 1TB SSD",
        category=ProductCategory.LAPTOP,
        max_budget=Decimal("80000"),
        required_specifications=[
            SpecificationRequirement(
                name="RAM",
                value="16GB",
                comparison="minimum",
                importance="required"
            )
        ],
        preferred_specifications=[
            SpecificationRequirement(
                name="Storage",
                value="1TB",
                comparison="exact",
                importance="preferred"
            )
        ],
        preferred_brands=["Dell"],
        preferred_features=["SSD"],
        result_limit=10
    )

    products = [
        Product(
            product_id="LAP001",
            name="Dell Inspiron Laptop",
            brand="Dell",
            category="laptop",
            price=Decimal("65000"),
            product_url="https://example.com/dell",
            source=ProductSource.AMAZON,
            specifications={"RAM": "16GB", "Storage": "1TB SSD"},
            rating=4.5,
            review_count=500
        ),
        Product(
            product_id="LAP002",
            name="HP Pavilion Laptop",
            brand="HP",
            category="laptop",
            price=Decimal("75000"),
            product_url="https://example.com/hp",
            source=ProductSource.FLIPKART,
            specifications={"RAM": "16GB", "Storage": "512GB SSD"},
            rating=4.8,
            review_count=700
        ),
        Product(
            product_id="LAP003",
            name="Lenovo IdeaPad Laptop",
            brand="Lenovo",
            category="laptop",
            price=Decimal("70000"),
            product_url="https://example.com/lenovo",
            source=ProductSource.CROMA,
            specifications={"RAM": "16GB", "Storage": "1TB SSD"},
            rating=4.6,
            review_count=600
        )
    ]

    engine = RecommendationEngine()
    ranked_products = engine.recommend(products, requirements)

    print("\n========== RECOMMENDATION PIPELINE RESULTS ==========")

    for index, product in enumerate(ranked_products, start=1):
        print(
            f"{index}. {product.name} | "
            f"Brand: {product.brand} | "
            f"Price: ₹{product.price}"
        )

    print("\nRecommendation summary:")
    print(engine.last_recommendation_summary)

    scores = engine.last_recommendation_summary["scores"]

    # Verify product count
    assert len(ranked_products) == 3

    # Verify ranking
    assert ranked_products[0].product_id == "LAP001"
    assert ranked_products[1].product_id == "LAP003"
    assert ranked_products[2].product_id == "LAP002"

    # Verify recommendation scores
    assert scores["LAP001"] > scores["LAP003"]
    assert scores["LAP003"] > scores["LAP002"]

    print("\nALL RECOMMENDATION PIPELINE TESTS PASSED!")


if __name__ == "__main__":
    run_test()
