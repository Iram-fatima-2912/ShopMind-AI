
from decimal import Decimal
from typing import Any

from models.product import Product


class ProductComparisonEngine:
    """
    Compares products using price, specifications, ratings,
    discounts, availability and recommendation scores.
    """

    @staticmethod
    def _product_key(product: Product) -> str:
        return f"{product.source.value}:{product.product_id}"

    @staticmethod
    def calculate_discount(product: Product) -> int | None:
        original = product.original_price
        current = product.price

        if (
            original is None
            or current is None
            or original <= 0
            or current >= original
        ):
            return None

        return round(
            float((original - current) / original * 100)
        )

    @staticmethod
    def _get_specifications(product: Product) -> dict[str, str]:
        return {
            str(key): str(value)
            for key, value in product.specifications.items()
        }

    def compare(
        self,
        products: list[Product],
        recommendation_summary: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Generate a structured comparison of two or more products.

        Recommendation scores are optional. When provided, both
        source-qualified and legacy product ID keys are supported.
        """

        if len(products) < 2:
            raise ValueError(
                "At least two products are required for comparison."
            )

        recommendation_summary = recommendation_summary or {}

        scores = recommendation_summary.get("scores", {})
        unique_scores = recommendation_summary.get("unique_scores", {})
        breakdowns = recommendation_summary.get("score_breakdown", {})

        compared_products = []

        for product in products:
            key = self._product_key(product)

            recommendation_score = unique_scores.get(
                key,
                scores.get(product.product_id)
            )

            score_breakdown = breakdowns.get(key, {})

            compared_products.append({
                "product_id": product.product_id,
                "name": product.name,
                "brand": product.brand,
                "source": product.source.value,
                "price": (
                    float(product.price)
                    if product.price is not None else None
                ),
                "original_price": (
                    float(product.original_price)
                    if product.original_price is not None else None
                ),
                "currency": product.currency,
                "discount_percentage": self.calculate_discount(product),
                "rating": product.rating,
                "review_count": product.review_count,
                "availability": product.availability,
                "seller": product.seller_name,
                "image_url": product.image_url,
                "product_url": product.product_url,
                "specifications": self._get_specifications(product),
                "recommendation_score": recommendation_score,
                "score_breakdown": score_breakdown
            })

        prices = [
            item["price"]
            for item in compared_products
            if item["price"] is not None
        ]

        ratings = [
            item for item in compared_products
            if item["rating"] is not None
        ]

        discounts = [
            item for item in compared_products
            if item["discount_percentage"] is not None
        ]

        best_price = (
            min(
                compared_products,
                key=lambda item: item["price"]
                if item["price"] is not None else float("inf")
            )
            if prices else None
        )

        best_rating = (
            max(
                ratings,
                key=lambda item: item["rating"]
            )
            if ratings else None
        )

        best_discount = (
            max(
                discounts,
                key=lambda item: item["discount_percentage"]
            )
            if discounts else None
        )

        available_products = [
            item for item in compared_products
            if item["availability"] is True
        ]

        recommended_product = None

        scored_products = [
            item for item in compared_products
            if item["recommendation_score"] is not None
        ]

        if scored_products:
            recommended_product = max(
                scored_products,
                key=lambda item: item["recommendation_score"]
            )

        # Find specification keys shared by all products.
        common_spec_keys = set(
            compared_products[0]["specifications"].keys()
        )

        for item in compared_products[1:]:
            common_spec_keys.intersection_update(
                item["specifications"].keys()
            )

        common_specifications = {
            key: {
                item["name"]: item["specifications"][key]
                for item in compared_products
            }
            for key in sorted(common_spec_keys)
        }

        return {
            "total_products": len(compared_products),
            "products": compared_products,
            "highlights": {
                "lowest_price": best_price["name"] if best_price else None,
                "highest_rating": best_rating["name"] if best_rating else None,
                "highest_discount": best_discount["name"] if best_discount else None,
                "recommended_product": (
                    recommended_product["name"]
                    if recommended_product else None
                ),
                "available_products": [
                    item["name"] for item in available_products
                ]
            },
            "common_specifications": common_specifications
        }
