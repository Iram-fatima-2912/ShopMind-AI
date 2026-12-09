
from decimal import Decimal

from models.product import Product, ProductSource
from modules.product_comparison import ProductComparisonEngine


def create_test_products():
    dell = Product(
        product_id="LAP001",
        name="Dell Inspiron Laptop",
        brand="Dell",
        category="Laptop",
        price=Decimal("65000"),
        original_price=Decimal("75000"),
        product_url="https://example.com/dell",
        source=ProductSource.AMAZON,
        specifications={
            "RAM": "16GB",
            "Storage": "1TB SSD",
            "Processor": "Intel Core i5"
        },
        availability=True,
        rating=4.5,
        review_count=120,
        seller_name="Dell Store"
    )

    hp = Product(
        product_id="LAP002",
        name="HP Pavilion Laptop",
        brand="HP",
        category="Laptop",
        price=Decimal("70000"),
        original_price=Decimal("80000"),
        product_url="https://example.com/hp",
        source=ProductSource.FLIPKART,
        specifications={
            "RAM": "8GB",
            "Storage": "512GB SSD",
            "Processor": "Intel Core i5"
        },
        availability=True,
        rating=4.2,
        review_count=95,
        seller_name="HP Store"
    )

    lenovo = Product(
        product_id="LAP003",
        name="Lenovo Gaming Laptop",
        brand="Lenovo",
        category="Laptop",
        price=Decimal("80000"),
        original_price=Decimal("80000"),
        product_url="https://example.com/lenovo",
        source=ProductSource.CROMA,
        specifications={
            "RAM": "32GB",
            "Storage": "1TB SSD",
            "Processor": "Intel Core i7"
        },
        availability=False,
        rating=4.7,
        review_count=200,
        seller_name="Lenovo Store"
    )

    return [dell, hp, lenovo]


def main():
    engine = ProductComparisonEngine()
    products = create_test_products()

    recommendation_summary = {
        "semantic_enabled": True,
        "scores": {
            "LAP001": 75.72,
            "LAP002": 65.30,
            "LAP003": 82.10
        },
        "unique_scores": {
            "Amazon India:LAP001": 75.72,
            "Flipkart:LAP002": 65.30,
            "Croma:LAP003": 82.10
        },
        "score_breakdown": {
            "Amazon India:LAP001": {
                "traditional_score": 65.18,
                "semantic_score": 52.69,
                "semantic_points": 10.54,
                "total_score": 75.72
            },
            "Flipkart:LAP002": {
                "traditional_score": 60.00,
                "semantic_score": 55.00,
                "semantic_points": 11.00,
                "total_score": 65.30
            },
            "Croma:LAP003": {
                "traditional_score": 70.00,
                "semantic_score": 60.00,
                "semantic_points": 12.00,
                "total_score": 82.10
            }
        }
    }

    result = engine.compare(
        products,
        recommendation_summary
    )

    print("\n========== PRODUCT COMPARISON ==========")

    assert result["total_products"] == 3
    print("PRODUCT COUNT PASSED")

    assert result["highlights"]["lowest_price"] == "Dell Inspiron Laptop"
    print("LOWEST PRICE CHECK PASSED")

    assert result["highlights"]["highest_rating"] == "Lenovo Gaming Laptop"
    print("HIGHEST RATING CHECK PASSED")

    assert result["highlights"]["highest_discount"] == "Dell Inspiron Laptop"
    print("HIGHEST DISCOUNT CHECK PASSED")

    assert result["highlights"]["recommended_product"] == "Lenovo Gaming Laptop"
    print("AI RECOMMENDATION SCORE CHECK PASSED")

    assert "Dell Inspiron Laptop" in result["highlights"]["available_products"]
    assert "Lenovo Gaming Laptop" not in result["highlights"]["available_products"]
    print("AVAILABILITY CHECK PASSED")

    assert "RAM" in result["common_specifications"]
    assert len(result["common_specifications"]["RAM"]) == 3
    print("COMMON SPECIFICATIONS CHECK PASSED")

    dell_result = result["products"][0]

    assert dell_result["discount_percentage"] == 13
    assert dell_result["recommendation_score"] == 75.72
    assert dell_result["score_breakdown"]["semantic_points"] == 10.54

    print("DISCOUNT AND SCORE BREAKDOWN CHECK PASSED")

    print("\n========== COMPARISON SUMMARY ==========")

    for product in result["products"]:
        print(
            f"{product['name']} | "
            f"Price: ₹{product['price']} | "
            f"Rating: {product['rating']} | "
            f"Discount: {product['discount_percentage']}% | "
            f"AI Score: {product['recommendation_score']}"
        )

    print("\nALL PRODUCT COMPARISON TESTS PASSED!")


if __name__ == "__main__":
    main()
