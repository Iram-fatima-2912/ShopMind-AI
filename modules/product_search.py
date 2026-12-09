
import asyncio

from pydantic import BaseModel, Field

from integrations.registry import ProviderRegistry
from models.product import Product, ProductSearchRequest, ProductSource
from modules.product_matcher import ProductMatcher
from modules.recommendation_engine import RecommendationEngine


# ==================================================
# PROVIDER SEARCH ERROR
# ==================================================

class ProviderSearchError(BaseModel):
    source: ProductSource
    message: str


# ==================================================
# PRODUCT SEARCH RESPONSE
# ==================================================

class ProductSearchResponse(BaseModel):
    query: str

    products: list[Product] = Field(default_factory=list)

    searched_sources: list[ProductSource] = Field(default_factory=list)
    unavailable_sources: list[ProductSource] = Field(default_factory=list)

    errors: list[ProviderSearchError] = Field(default_factory=list)

    total_results: int = 0

    # Database persistence
    database_saved: int = 0
    persistence_error: str | None = None

    # ChromaDB indexing
    vector_indexed: int = 0
    vector_error: str | None = None

       # Semantic search
    semantic_enabled: bool = False
    semantic_error: str | None = None

    # AI recommendation summary
    recommendation_summary: dict = Field(default_factory=dict)


# ==================================================
# PRODUCT SEARCH ENGINE
# ==================================================

class ProductSearchEngine:
    """
    Coordinates product searches across shopping providers.

    Pipeline:
    1. Search providers concurrently.
    2. Remove duplicate products.
    3. Save products in SQLite.
    4. Index products in ChromaDB.
    5. Retrieve semantic matches from ChromaDB.
    6. Apply price filters.
    7. Match customer requirements.
    8. Rank using hybrid AI scoring.
    9. Return results.
    """

    def __init__(
        self,
        registry: ProviderRegistry,
        db_session_factory=None
    ):

        self.registry = registry
        self.db_session_factory = db_session_factory

        self.product_matcher = ProductMatcher()
        self.recommendation_engine = RecommendationEngine()

        self.rag_service = None

    # ==================================================
    # PROVIDER SEARCH
    # ==================================================

    async def _search_provider(self, provider, request):

        try:
            products = await provider.search(request)

            return provider.source, products, None

        except Exception as error:

            return provider.source, [], str(error)

    # ==================================================
    # DATABASE AND VECTOR PERSISTENCE
    # ==================================================

    def _persist_products(self, products, response):

        if self.db_session_factory is None or not products:
            return

        from database.repositories.product_repository import (
            ProductRepository
        )

        db = self.db_session_factory()

        try:

            repository = ProductRepository(db)

            for product in products:

                repository.upsert(product)

                response.database_saved += 1

        except Exception as error:

            db.rollback()

            response.persistence_error = str(error)

            return

        finally:
            db.close()

        # Index saved products in ChromaDB.
        try:

            if self.rag_service is None:

                from rag.rag_service import RAGService

                self.rag_service = RAGService()

            for product in products:

                self.rag_service.index_product(product)

                response.vector_indexed += 1

        except Exception as error:

            response.vector_error = str(error)

    # ==================================================
    # SEMANTIC SEARCH
    # ==================================================

    def _get_semantic_scores(
        self,
        query: str,
        products: list[Product],
        response: ProductSearchResponse
    ) -> dict[str, float] | None:

        """
        Retrieves semantic matches from ChromaDB.

        ChromaDB uses cosine distance.

        Similarity = 1 - cosine distance

        Similarity is normalized to a 0-100 score.

        Product identity includes source and product_id
        to prevent collisions across shopping platforms.
        """

        if self.rag_service is None or not products:
            return None

        try:

            matches = self.rag_service.semantic_search(
                query,
                limit=max(len(products), 1)
            )

            semantic_scores = {}

            # Build identities for products in this search.
            current_product_keys = {
                self._product_key(product)
                for product in products
            }

            for match in matches:

                metadata = match.get("metadata") or {}

                product_id = metadata.get("product_id")
                source = metadata.get("source")
                distance = match.get("distance")

                if (
                    product_id is None
                    or source is None
                    or distance is None
                ):
                    continue

                product_key = f"{source}:{product_id}"

                # Ignore unrelated products already stored
                # in the persistent ChromaDB collection.
                if product_key not in current_product_keys:
                    continue

                cosine_distance = float(distance)

                similarity = 1.0 - cosine_distance

                # Keep similarity within the 0-1 range.
                similarity = max(
                    0.0,
                    min(similarity, 1.0)
                )

                semantic_score = similarity * 100.0

                semantic_scores[product_key] = round(
                    semantic_score,
                    2
                )

            if not semantic_scores:
                return None

            response.semantic_enabled = True

            return semantic_scores

        except Exception as error:

            response.semantic_error = str(error)

            return None

    # ==================================================
    # PRODUCT IDENTITY
    # ==================================================

    @staticmethod
    def _product_key(product: Product) -> str:

        source = getattr(
            product.source,
            "value",
            product.source
        )

        return f"{source}:{product.product_id}"

    # ==================================================
    # MAIN SEARCH PIPELINE
    # ==================================================

    async def search(
        self,
        request: ProductSearchRequest
    ) -> ProductSearchResponse:

        response = ProductSearchResponse(
            query=request.query
        )

        # --------------------------------------------------
        # GET AVAILABLE PROVIDERS
        # --------------------------------------------------

        providers = self.registry.get_available_providers(
            request.sources
        )

        response.unavailable_sources = [
            source
            for source in request.sources
            if not self.registry.is_registered(source)
        ]

        if not providers:
            return response

        # --------------------------------------------------
        # SEARCH PROVIDERS CONCURRENTLY
        # --------------------------------------------------

        results = await asyncio.gather(
            *[
                self._search_provider(provider, request)
                for provider in providers
            ]
        )

        # Collect provider results and errors.
        for source, products, error in results:

            response.searched_sources.append(source)

            if error:

                response.errors.append(
                    ProviderSearchError(
                        source=source,
                        message=error
                    )
                )

                continue

            response.products.extend(products)

        # --------------------------------------------------
        # REMOVE DUPLICATE PRODUCTS
        # --------------------------------------------------

        unique_products = {}

        for product in response.products:

            key = (
                product.source,
                product.product_id
            )

            unique_products[key] = product

        response.products = list(
            unique_products.values()
        )

        # --------------------------------------------------
        # SAVE TO SQLITE AND CHROMADB
        # --------------------------------------------------

        self._persist_products(
            response.products,
            response
        )

        # --------------------------------------------------
        # RETRIEVE SEMANTIC SCORES
        # --------------------------------------------------

        semantic_scores = self._get_semantic_scores(
            request.query,
            response.products,
            response
        )

        # --------------------------------------------------
        # MINIMUM PRICE FILTER
        # --------------------------------------------------

        if request.min_price is not None:

            response.products = [
                product
                for product in response.products
                if product.price is not None
                and product.price >= request.min_price
            ]

        # --------------------------------------------------
        # MAXIMUM PRICE FILTER
        # --------------------------------------------------

        if request.max_price is not None:

            response.products = [
                product
                for product in response.products
                if product.price is not None
                and product.price <= request.max_price
            ]

        # --------------------------------------------------
        # REQUIREMENT MATCHING
        # --------------------------------------------------

        if request.requirements is not None:

            response.products = self.product_matcher.match_products(
                response.products,
                request.requirements
            )

            # --------------------------------------------------
            # HYBRID AI RECOMMENDATIONS
            # --------------------------------------------------
            # --------------------------------------------------
            # HYBRID AI RECOMMENDATIONS
            # --------------------------------------------------

            response.products = self.recommendation_engine.recommend(
                response.products,
                request.requirements,
                semantic_scores=semantic_scores
            )

            response.recommendation_summary = (
                self.recommendation_engine.last_recommendation_summary
            )
        # --------------------------------------------------
        # FINAL RESULTS
        # --------------------------------------------------

        response.products = response.products[:request.limit]

        response.total_results = len(response.products)

        return response
