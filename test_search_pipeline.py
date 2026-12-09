
import asyncio
from decimal import Decimal

from integrations.registry import ProviderRegistry
from models.product import (
    Product,
    ProductSource,
    ProductSearchRequest
)
from models.shopping_requirements import (
    ShoppingRequirements,
    ProductCategory,
    SpecificationRequirement
)
from modules.product_search import ProductSearchEngine


# --------------------------------------------------
# MOCK SHOPPING PROVIDER
# --------------------------------------------------

class MockShoppingProvider:

    source = ProductSource.AMAZON

    async def search(self, request):

        return [

            # Product 1: Should match.
            Product(
                product_id="LAP001",
                name="Dell Inspiron Laptop",
                brand="Dell",
                category="laptop",
                price=Decimal("65000"),
                product_url="https://example.com/dell",
                source=self.source,
                specifications={
                    "RAM": "16GB",
                    "Storage": "1TB SSD"
                },
                rating=4.5,
                review_count=500
            ),

            # Product 2: Should fail RAM requirement.
            Product(
                product_id="LAP002",
                name="HP Pavilion Laptop",
                brand="HP",
                category="laptop",
                price=Decimal("75000"),
                product_url="https://example.com/hp",
                source=self.source,
                specifications={
                    "RAM": "8GB",
                    "Storage": "512GB SSD"
                },
                rating=4.3,
                review_count=300
            ),

            # Product 3: Should fail budget.
            Product(
                product_id="LAP003",
                name="Lenovo Gaming Laptop",
                brand="Lenovo",
                category="laptop",
                price=Decimal("95000"),
                product_url="https://example.com/lenovo",
                source=self.source,
                specifications={
                    "RAM": "32GB",
                    "Storage": "1TB SSD"
                },
                rating=4.7,
                review_count=800
            )
        ]


# --------------------------------------------------
# MOCK PROVIDER REGISTRY
# --------------------------------------------------

class MockProviderRegistry:

    def __init__(self):

        self.provider = MockShoppingProvider()

    def get_available_providers(self, sources):

        if self.provider.source in sources:
            return [self.provider]

        return []

    def is_registered(self, source):

        return source == self.provider.source


# --------------------------------------------------
# COMPLETE SEARCH PIPELINE TEST
# --------------------------------------------------

async def run_test():

    registry = MockProviderRegistry()

    engine = ProductSearchEngine(registry)

    requirements = ShoppingRequirements(
        original_query="Laptop under 80000 with at least 16GB RAM",
        category=ProductCategory.LAPTOP,
        max_budget=Decimal("80000"),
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
        max_price=Decimal("80000"),
        sources=[ProductSource.AMAZON],
        limit=10,
        requirements=requirements
    )

    response = await engine.search(request)

    print("\n========== SEARCH PIPELINE RESULTS ==========")

    print("Query:", response.query)

    print("Searched sources:", response.searched_sources)

    print("Unavailable sources:", response.unavailable_sources)

    print("Total results:", response.total_results)

    print("\nMatched products:")

    for product in response.products:

        print(
            product.name,
            "| Price:", product.price,
            "| RAM:", product.specifications.get("RAM")
        )

    print("\nFilter summary:", engine.product_matcher.last_filter_summary)

    print("\nProvider errors:", response.errors)

    # --------------------------------------------------
    # ASSERTIONS
    # --------------------------------------------------

    assert response.total_results == 1

    assert len(response.products) == 1

    assert response.products[0].product_id == "LAP001"

    assert response.products[0].name == "Dell Inspiron Laptop"

    assert response.products[0].price <= Decimal("80000")

    assert response.products[0].specifications["RAM"] == "16GB"

    assert not response.errors

    print("\nALL SEARCH PIPELINE TESTS PASSED!")


if __name__ == "__main__":

    asyncio.run(run_test())
