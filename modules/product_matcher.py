
import re
from decimal import Decimal, InvalidOperation

from models.product import Product
from models.shopping_requirements import (
    ProductCategory,
    ShoppingRequirements,
    SpecificationRequirement
)


class ProductMatcher:
    """
    Filters and scores products against structured shopping requirements.

    Required requirements are enforced conservatively.
    Preferred requirements contribute to the relevance score.

    Supports unit normalization for storage and frequency values.
    """

    CATEGORY_ALIASES = {
        ProductCategory.SMARTPHONE: [
            "smartphone", "mobile", "mobile phone", "phone"
        ],
        ProductCategory.LAPTOP: [
            "laptop", "notebook"
        ],
        ProductCategory.TABLET: [
            "tablet", "ipad"
        ],
        ProductCategory.DESKTOP: [
            "desktop", "pc", "computer"
        ],
        ProductCategory.SMARTWATCH: [
            "smartwatch", "smart watch"
        ],
        ProductCategory.HEADPHONES: [
            "headphones", "earphones", "earbuds", "headset"
        ],
        ProductCategory.CAMERA: [
            "camera", "dslr", "mirrorless"
        ],
        ProductCategory.TELEVISION: [
            "television", "smart tv", "tv"
        ],
        ProductCategory.APPLIANCE: [
            "home appliance", "washing machine",
            "refrigerator", "microwave", "air conditioner"
        ],
        ProductCategory.FASHION: [
            "fashion", "clothing", "clothes", "shoes"
        ],
        ProductCategory.BEAUTY: [
            "beauty", "skincare", "makeup", "cosmetics"
        ],
        ProductCategory.FURNITURE: [
            "furniture", "sofa", "chair", "bed"
        ],
        ProductCategory.ACCESSORY: [
            "accessory", "charger", "keyboard",
            "mouse", "power bank"
        ]
    }

    # Conversion factors use a common base unit.
    UNIT_CONVERSIONS = {
        "storage": {
            "mb": Decimal("0.001"),
            "gb": Decimal("1"),
            "tb": Decimal("1024")
        },
        "frequency": {
            "mhz": Decimal("1"),
            "ghz": Decimal("1000")
        }
    }

    UNIT_ALIASES = {
        "mb": "mb",
        "gb": "gb",
        "tb": "tb",
        "mhz": "mhz",
        "ghz": "ghz"
    }

    def __init__(self):
        self.last_filter_summary = {}

    # --------------------------------------------------
    # MAIN MATCHING METHOD
    # --------------------------------------------------

    def match_products(
        self,
        products: list[Product],
        requirements: ShoppingRequirements
    ) -> list[Product]:

        matched_products = []

        for product in products:

            if not self._matches_category(
                product, requirements.category
            ):
                continue

            if not self._matches_budget(
                product, requirements
            ):
                continue

            if self._has_excluded_brand(
                product, requirements
            ):
                continue

            if self._has_excluded_feature(
                product, requirements
            ):
                continue

            if not self._matches_required_specifications(
                product,
                requirements.required_specifications
            ):
                continue

            matched_products.append(product)

        matched_products.sort(
            key=lambda product: self.calculate_score(
                product, requirements
            ),
            reverse=True
        )

        self.last_filter_summary = {
            "input_count": len(products),
            "matched_count": len(matched_products),
            "filtered_count": len(products) - len(matched_products)
        }

        return matched_products[:requirements.result_limit]

    # --------------------------------------------------
    # CATEGORY MATCHING
    # --------------------------------------------------

    def _matches_category(
        self,
        product: Product,
        category: ProductCategory
    ) -> bool:

        if category == ProductCategory.OTHER:
            return True

        product_text = " ".join([
            product.name or "",
            product.category or "",
            product.description or ""
        ]).lower()

        aliases = self.CATEGORY_ALIASES.get(category, [])

        return any(
            re.search(
                r"\b" + re.escape(alias) + r"\b",
                product_text
            )
            for alias in aliases
        )

    # --------------------------------------------------
    # BUDGET MATCHING
    # --------------------------------------------------

    def _matches_budget(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> bool:

        price = product.price

        if price is None:
            return (
                requirements.min_budget is None
                and requirements.max_budget is None
            )

        if (
            requirements.min_budget is not None
            and price < requirements.min_budget
        ):
            return False

        if (
            requirements.max_budget is not None
            and price > requirements.max_budget
        ):
            return False

        return True

    # --------------------------------------------------
    # BRAND MATCHING
    # --------------------------------------------------

    def _has_excluded_brand(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> bool:

        brand = (product.brand or "").lower()

        if not brand:
            return False

        return any(
            excluded.lower() in brand
            for excluded in requirements.excluded_brands
        )

    # --------------------------------------------------
    # PRODUCT TEXT AND FEATURE MATCHING
    # --------------------------------------------------

    def _product_text(
        self,
        product: Product
    ) -> str:

        values = [
            product.name or "",
            product.description or "",
            product.category or "",
            product.brand or ""
        ]

        values.extend(
            f"{key} {value}"
            for key, value in product.specifications.items()
        )

        return " ".join(values).lower()

    def _has_excluded_feature(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> bool:

        product_text = self._product_text(product)

        return any(
            feature.lower() in product_text
            for feature in requirements.excluded_features
        )

    # --------------------------------------------------
    # REQUIRED SPECIFICATIONS
    # --------------------------------------------------

    def _matches_required_specifications(
        self,
        product: Product,
        specifications: list[SpecificationRequirement]
    ) -> bool:

        for requirement in specifications:

            if requirement.importance.lower() != "required":
                continue

            actual_value = self._get_specification_value(
                product,
                requirement.name
            )

            if actual_value is None:
                return False

            if not self._compare_specification(
                actual_value,
                requirement
            ):
                return False

        return True

    def _get_specification_value(
        self,
        product: Product,
        name: str
    ) -> str | None:

        for key, value in product.specifications.items():

            if key.strip().lower() == name.strip().lower():
                return str(value)

        return None

    # --------------------------------------------------
    # NUMERIC VALUE AND UNIT EXTRACTION
    # --------------------------------------------------

    def _extract_numeric_and_unit(
        self,
        value: str
    ) -> tuple[Decimal, str | None] | None:

        normalized = value.lower().replace(",", "").strip()

        match = re.search(
            r"(\d+(?:\.\d+)?)\s*(tb|gb|mb|ghz|mhz)?\b",
            normalized
        )

        if not match:
            return None

        try:
            number = Decimal(match.group(1))
        except InvalidOperation:
            return None

        unit = match.group(2)

        return number, unit

    # --------------------------------------------------
    # UNIT NORMALIZATION
    # --------------------------------------------------

    def _normalize_numeric_value(
        self,
        value: str,
        specification_name: str
    ) -> tuple[Decimal, str | None] | None:

        extracted = self._extract_numeric_and_unit(value)

        if extracted is None:
            return None

        number, unit = extracted

        name = specification_name.lower()

        if any(word in name for word in ["storage", "memory"]):
            unit_family = "storage"

        elif any(word in name for word in [
            "frequency", "clock", "processor speed"
        ]):
            unit_family = "frequency"

        else:
            unit_family = None

        if unit_family is None or unit is None:
            return number, unit

        conversion = self.UNIT_CONVERSIONS[unit_family]

        if unit not in conversion:
            return number, unit

        return number * conversion[unit], unit_family

    # --------------------------------------------------
    # SPECIFICATION COMPARISON
    # --------------------------------------------------

    def _compare_specification(
        self,
        actual_value: str,
        requirement: SpecificationRequirement
    ) -> bool:

        comparison = (
            requirement.comparison or "exact"
        ).lower()

        actual = self._normalize_numeric_value(
            actual_value,
            requirement.name
        )

        expected = self._normalize_numeric_value(
            requirement.value,
            requirement.name
        )

        if actual is not None and expected is not None:

            actual_number, actual_unit = actual
            expected_number, expected_unit = expected

            # Do not compare incompatible units.
            if (
                actual_unit is not None
                and expected_unit is not None
                and actual_unit != expected_unit
            ):
                return (
                    requirement.value.lower()
                    in actual_value.lower()
                )

            if comparison == "minimum":
                return actual_number >= expected_number

            if comparison == "maximum":
                return actual_number <= expected_number

            if comparison == "exact":
                return actual_number == expected_number

            if comparison == "preferred":
                return (
                    requirement.value.lower() in actual_value.lower()
                    or actual_number == expected_number
                )

        # Text-based comparison when numeric comparison is unavailable.
        return requirement.value.lower() in actual_value.lower()

    # --------------------------------------------------
    # PRODUCT SCORING
    # --------------------------------------------------

    def calculate_score(
        self,
        product: Product,
        requirements: ShoppingRequirements
    ) -> float:

        score = 0.0

        product_text = self._product_text(product)

        # Preferred brand.
        if product.brand:

            if any(
                brand.lower() in product.brand.lower()
                for brand in requirements.preferred_brands
            ):
                score += 20

        # Preferred features.
        for feature in requirements.preferred_features:

            if feature.lower() in product_text:
                score += 10

        # Preferred specifications.
        for requirement in requirements.preferred_specifications:

            actual_value = self._get_specification_value(
                product,
                requirement.name
            )

            if actual_value and self._compare_specification(
                actual_value,
                requirement
            ):
                score += 10

        # Product ratings.
        if product.rating is not None:
            score += float(product.rating) * 2

        # Popularity, with a small capped contribution.
        if product.review_count is not None:
            score += min(product.review_count / 100, 5)

        return score
