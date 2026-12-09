
from decimal import Decimal

from database.connection import SessionLocal
from integrations.registry import ProviderRegistry
from models.product import ProductSearchRequest, ProductSource
from modules.product_search import (
    ProductSearchEngine,
    ProductSearchResponse
)
from modules.requirement_parser import RequirementParser


class ProductSearchService:
    """
    Main service connecting natural-language shopping requests,
    product search, and database persistence.
    """

    def __init__(self, registry: ProviderRegistry):
        self.registry = registry

        self.search_engine = ProductSearchEngine(
            registry=self.registry,
            db_session_factory=SessionLocal
        )

        self.requirement_parser = RequirementParser()

    async def search_products(
        self,
        query: str,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        sources: list[ProductSource] | None = None,
        limit: int = 20
    ) -> ProductSearchResponse:

        query = query.strip()

        if len(query) < 2:
            raise ValueError(
                "Please enter a valid product search query."
            )

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise ValueError(
                "Minimum price cannot exceed maximum price."
            )

        parsing_result = self.requirement_parser.parse(
            query,
            use_ai=True
        )

        if not parsing_result.success:
            raise ValueError(
                parsing_result.error_message
                or "Unable to understand the shopping request."
            )

        requirements = parsing_result.requirements

        if requirements is None:
            raise ValueError(
                "The requirement parser did not return requirements."
            )

        if min_price is None:
            min_price = requirements.min_budget

        if max_price is None:
            max_price = requirements.max_budget

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise ValueError(
                "Minimum price cannot exceed maximum price."
            )

        if sources is None:
            sources = list(ProductSource)

        request = ProductSearchRequest(
            query=query,
            min_price=min_price,
            max_price=max_price,
            sources=sources,
            limit=limit,
            requirements=requirements
        )

        response = await self.search_engine.search(request)

        return response
