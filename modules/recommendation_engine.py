
from models.product import Product
from models.shopping_requirements import ShoppingRequirements
from modules.product_matcher import ProductMatcher


class RecommendationEngine:
    """
    Ranks products using customer preferences and hybrid AI scoring.

    Classic scoring:
        Specifications: 30
        Brand: 15
        Features: 15
        Rating: 20
        Value: 20

    Hybrid scoring:
        Existing recommendation factors: 80 points
        RAG semantic relevance: 20 points

    Essential requirements must be filtered before products
    reach this recommendation engine.
    """

    WEIGHTS = {
        "specifications": 30,
        "brand": 15,
        "features": 15,
        "rating": 20,
        "value": 20,
        "semantic": 20
    }

    LEGACY_SCORE_WEIGHT = 0.80

    RATING_PRIOR = 4.0
    RATING_PRIOR_COUNT = 20

    def __init__(self):
        self.last_recommendation_summary = {}
        self.matcher = ProductMatcher()

    # --------------------------------------------------
    # PRODUCT IDENTITY
    # --------------------------------------------------

    def _product_key(self, product: Product) -> str:
        """
        Creates a unique identity across shopping platforms.
        """

        source = getattr(product.source, "value", product.source)

        return f"{source}:{product.product_id}"

    # --------------------------------------------------
    # MAIN RECOMMENDATION METHOD
    # --------------------------------------------------

    def recommend(
        self,
        products: list[Product],
        requirements: ShoppingRequirements,
        semantic_scores: dict[str, float] | None = None
    ) -> list[Product]:

        if not products:
            self.last_recommendation_summary = {
                "input_count": 0,
                "recommended_count": 0,
                "top_product": None,
                "scores": {},
                "semantic_enabled": semantic_scores is not None
            }
            return []

        scored_products = []

        for product in products:

            semantic_score = None

            if semantic_scores is not None:
                semantic_score = semantic_scores.get(
                    self._product_key(product),
                    0.0
                )

            score_details = self.calculate_score(
                product,
                requirements,
                products,
                semantic_score=semantic_score
            )

            scored_products.append(
                (product, score_details)
            )

        # Highest recommendation score first.
        scored_products.sort(
            key=lambda item: item[1]["total_score"],
            reverse=True
        )

        recommended_products = [
            product
            for product, score in scored_products
        ]

        final_products = recommended_products[
            :requirements.result_limit
        ]

        self.last_recommendation_summary = {
            "input_count": len(products),
            "recommended_count": len(final_products),
            "top_product": (
                final_products[0].name
                if final_products
                else None
            ),
            # Keep the original product_id keys for backward compatibility.
"scores": {
    product.product_id: score["total_score"]
    for product, score in scored_products
},

# Unique keys prevent collisions across shopping platforms.
"unique_scores": {
    self._product_key(product): score["total_score"]
    for product, score in scored_products
},
            "semantic_enabled": semantic_scores is not None,
            "score_breakdown": {
                self._product_key(product): score
                for product, score in scored_products
            }
        }

        return final_products

    # --------------------------------------------------
    # COMPLETE SCORE CALCULATION
    # --------------------------------------------------

    def calculate_score(
        self,
        product: Product,
        requirements: ShoppingRequirements,
        products: list[Product],
        semantic_score: float | None = None
    ) -> dict:

        specification_score = self._specification_score(
            product,
            requirements
        )

        brand_score = self._brand_score(
            product,
            requirements
        )

        feature_score = self._feature_score(
            product,
            requirements
        )

        rating_score = self._rating_score(product)

        value_score = self._value_score(
            product,
            products,
            requirements
        )

        # Original recommendation score: maximum 100.
        legacy_total = (
            specification_score
            + brand_score
            + feature_score
            + rating_score
            + value_score
        )

        legacy_total = min(max(legacy_total, 0.0), 100.0)

        semantic_points = 0.0

        if semantic_score is None:
            # Preserve the original scoring behavior when
            # semantic search is unavailable or not supplied.
            total_score = legacy_total
            legacy_points = legacy_total

        else:
            # Hybrid scoring: 80% traditional + 20% semantic.
            legacy_points = (
                legacy_total * self.LEGACY_SCORE_WEIGHT
            )

            normalized_semantic_score = min(
                max(float(semantic_score), 0.0),
                100.0
            )

            semantic_points = (
                normalized_semantic_score
                / 100.0
                * self.WEIGHTS["semantic"]
            )

            total_score = legacy_points + semantic_points

        return {
            "specifications": round(specification_score, 2),
            "brand": round(brand_score, 2),
            "features": round(feature_score, 2),
            "rating": round(rating_score, 2),
            "value": round(value_score, 2),
            "legacy_score": round(legacy_points, 2),
            "semantic_score": (
                round(float(semantic_score), 2)
                if semantic_score is not None
                else None
            ),
            "semantic_points": round(semantic_points, 2),
            "total_score": round(
                min(max(total_score, 0.0), 100.0),
                2
            )
        }

    # --------------------------------------------------
    # SPECIFICATION SCORE (30 POINTS)
    # --------------------------------------------------

    def _specification_score(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> float:

        preferred = requirements.preferred_specifications

        if not preferred:
            return float(self.WEIGHTS["specifications"])

        total_points = 0.0

        for requirement in preferred:

            actual_value = self._get_specification(
                product,
                requirement.name
            )

            if actual_value is None:
                # Missing information receives neutral credit.
                total_points += 0.5
                continue

            if self._specification_matches(
                actual_value,
                requirement
            ):
                total_points += 1.0

        return (
            total_points / len(preferred)
        ) * self.WEIGHTS["specifications"]

    # --------------------------------------------------
    # BRAND SCORE (15 POINTS)
    # --------------------------------------------------

    def _brand_score(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> float:

        preferred_brands = requirements.preferred_brands

        if not preferred_brands:
            return float(self.WEIGHTS["brand"])

        brand = (product.brand or "").strip().casefold()

        if not brand:
            return self.WEIGHTS["brand"] * 0.5

        if any(
            item.strip().casefold() in brand
            for item in preferred_brands
        ):
            return float(self.WEIGHTS["brand"])

        return 0.0

    # --------------------------------------------------
    # FEATURE SCORE (15 POINTS)
    # --------------------------------------------------

    def _feature_score(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> float:

        preferred_features = requirements.preferred_features

        if not preferred_features:
            return float(self.WEIGHTS["features"])

        product_text = self._product_text(product)

        matched = sum(
            1
            for feature in preferred_features
            if feature.strip().casefold() in product_text
        )

        return (
            matched / len(preferred_features)
        ) * self.WEIGHTS["features"]

    # --------------------------------------------------
    # RATING SCORE (20 POINTS)
    # --------------------------------------------------

    def _adjusted_rating(
        self,
        product: Product
    ) -> float:

        rating = product.rating
        review_count = product.review_count or 0

        if rating is None:
            rating = self.RATING_PRIOR
            review_count = 0

        adjusted_rating = (
            (float(rating) * review_count)
            + (
                self.RATING_PRIOR
                * self.RATING_PRIOR_COUNT
            )
        ) / (
            review_count + self.RATING_PRIOR_COUNT
        )

        return adjusted_rating

    def _rating_score(
        self,
        product: Product
    ) -> float:

        adjusted_rating = self._adjusted_rating(product)

        return (
            adjusted_rating / 5
        ) * self.WEIGHTS["rating"]

    # --------------------------------------------------
    # VALUE FOR MONEY SCORE (20 POINTS)
    # --------------------------------------------------

    def _value_score(
        self,
        product: Product,
        products: list[Product],
        requirements: ShoppingRequirements
    ) -> float:

        if product.price is None or product.price <= 0:
            return 0.0

        price = float(product.price)
        budget = requirements.max_budget

        if budget is not None and budget > 0:

            budget_value = float(budget)

            if price > budget_value:
                return 0.0

            price_competitiveness = (
                budget_value - price
            ) / budget_value

        else:

            available_prices = [
                float(item.price)
                for item in products
                if item.price is not None
                and item.price > 0
            ]

            if not available_prices:
                return 0.0

            lowest_price = min(available_prices)
            highest_price = max(available_prices)

            if highest_price == lowest_price:
                price_competitiveness = 1.0

            else:
                price_competitiveness = (
                    highest_price - price
                ) / (
                    highest_price - lowest_price
                )

        adjusted_rating = self._adjusted_rating(product)

        quality_factor = (
            0.5 + 0.5 * (adjusted_rating / 5)
        )

        final_value_score = (
            price_competitiveness
            * quality_factor
            * self.WEIGHTS["value"]
        )

        return max(
            0.0,
            min(final_value_score, self.WEIGHTS["value"])
        )

    # --------------------------------------------------
    # HELPER METHODS
    # --------------------------------------------------

    def _get_specification(
        self,
        product: Product,
        name: str
    ) -> str | None:

        for key, value in product.specifications.items():

            if key.strip().casefold() == name.strip().casefold():
                return str(value)

        return None

    def _specification_matches(
        self,
        actual_value: str,
        requirement
    ) -> bool:

        return self.matcher._compare_specification(
            actual_value,
            requirement
        )

    def _product_text(
        self,
        product: Product
    ) -> str:

        values = [
            product.name or "",
            product.brand or "",
            product.category or "",
            product.description or ""
        ]

        values.extend(
            f"{key} {value}"
            for key, value in product.specifications.items()
        )

        return " ".join(values).casefold()
