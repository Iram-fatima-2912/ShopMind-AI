
import json
import os
import re
from decimal import Decimal
from typing import Any

from dotenv import load_dotenv

from models.shopping_requirements import (
    ProductCategory,
    RequirementParsingResponse,
    ShoppingRequirements,
    SpecificationRequirement,
)


# --------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# REQUIREMENT PARSER
# --------------------------------------------------

class RequirementParser:

    def __init__(self):

        self.api_key = os.getenv("GROQ_API_KEY")

        self.model = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        )

    # --------------------------------------------------
    # MAIN PARSING METHOD
    # --------------------------------------------------

    def parse(
        self,
        query: str,
        use_ai: bool = True
    ) -> RequirementParsingResponse:

        query = query.strip()

        if len(query) < 2:

            return RequirementParsingResponse(
                success=False,
                clarification_needed=True,
                clarification_question="Please describe the product you are looking for.",
                extraction_method="none",
                error_message="Shopping request is too short."
            )

        # Try AI extraction when an API key is available.
        if use_ai and self.api_key:

            try:

                return self._parse_with_ai(query)

            except Exception as error:

                # If AI fails, continue with rule-based extraction.
                fallback = self._parse_with_rules(query)

                fallback.error_message = (
                    "AI extraction was unavailable. "
                    "Rule-based extraction was used instead. "
                    f"Details: {str(error)[:250]}"
                )

                return fallback

        # Rule-based extraction works without an API key.
        return self._parse_with_rules(query)

    # --------------------------------------------------
    # AI-BASED EXTRACTION
    # --------------------------------------------------

    def _parse_with_ai(
        self,
        query: str
    ) -> RequirementParsingResponse:

        from groq import Groq

        client = Groq(
            api_key=self.api_key,
            timeout=30.0,
            max_retries=1
        )

        system_prompt = """
You are the requirement extraction engine for ShopMind AI,
an intelligent Indian shopping assistant.

Your task is to understand a customer's shopping request
and convert it into structured JSON.

Rules:

1. Identify the product category.
2. Extract minimum and maximum budgets.
3. Use INR as the currency for Indian rupee requests.
4. Extract intended usage.
5. Extract required specifications.
6. Extract preferred specifications separately.
7. Identify preferred and excluded brands.
8. Identify preferred and excluded features.
9. Never invent requirements that the customer did not mention.
10. Use null when a value is unknown.
11. Use an empty list when no values are available.
12. Preserve the original customer request exactly.
13. Budget amounts must be plain numeric values.
14. Specification values must be strings.
15. Do not recommend products. Only extract requirements.

Valid product categories:

smartphone, laptop, tablet, desktop, smartwatch,
headphones, camera, television, home_appliance,
fashion, beauty, furniture, accessory, other.

For specifications:

- comparison can be minimum, maximum, exact or preferred.
- importance must be required or preferred.

Return ONLY a valid JSON object with this structure:

{
  "requirements": {
    "original_query": "customer request",
    "category": "laptop",
    "category_description": "Laptop",
    "min_budget": null,
    "max_budget": 80000,
    "currency": "INR",
    "intended_usage": ["programming", "gaming"],
    "required_specifications": [
      {
        "name": "RAM",
        "value": "16GB",
        "comparison": "minimum",
        "importance": "required"
      }
    ],
    "preferred_specifications": [],
    "preferred_brands": [],
    "excluded_brands": [],
    "preferred_features": [],
    "excluded_features": [],
    "sort_preference": null,
    "result_limit": 20,
    "additional_notes": []
  },
  "clarification_needed": false,
  "clarification_question": null,
  "confidence": 0.95
}
"""

        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": query
                }
            ],
            response_format={
                "type": "json_object"
            },
            temperature=0.1,
            max_completion_tokens=2000
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("The AI returned an empty response.")

        data = json.loads(content)

        requirements_data = data.get("requirements")

        if not isinstance(requirements_data, dict):
            raise ValueError(
                "The AI response does not contain valid requirements."
            )

        # Always preserve the actual user request.
        requirements_data["original_query"] = query

        requirements = ShoppingRequirements.model_validate(
            requirements_data
        )

        return RequirementParsingResponse(
            success=True,
            requirements=requirements,
            clarification_needed=bool(
                data.get("clarification_needed", False)
            ),
            clarification_question=data.get(
                "clarification_question"
            ),
            confidence=self._safe_confidence(
                data.get("confidence", 0.85)
            ),
            extraction_method="groq_ai"
        )

    # --------------------------------------------------
    # RULE-BASED EXTRACTION
    # --------------------------------------------------

    def _parse_with_rules(
        self,
        query: str
    ) -> RequirementParsingResponse:

        lower_query = query.lower()

        category = self._detect_category(lower_query)

        min_budget, max_budget = self._extract_budget(
            lower_query
        )

        required_specs, preferred_specs = (
            self._extract_specifications(lower_query)
        )

        usage = self._extract_usage(lower_query)

        preferred_brands = self._extract_brands(
            lower_query
        )

        preferred_features = self._extract_features(
            lower_query
        )

        requirements = ShoppingRequirements(
            original_query=query,
            category=category,
            category_description=(
                category.value.replace("_", " ").title()
                if category != ProductCategory.OTHER
                else None
            ),
            min_budget=min_budget,
            max_budget=max_budget,
            currency="INR",
            intended_usage=usage,
            required_specifications=required_specs,
            preferred_specifications=preferred_specs,
            preferred_brands=preferred_brands,
            preferred_features=preferred_features
        )

        clarification_needed = (
            category == ProductCategory.OTHER
        )

        clarification_question = None

        if clarification_needed:
            clarification_question = (
                "What type of product are you looking for? "
                "For example, a smartphone, laptop, tablet or camera."
            )

        confidence = 0.65 if not clarification_needed else 0.30

        return RequirementParsingResponse(
            success=True,
            requirements=requirements,
            clarification_needed=clarification_needed,
            clarification_question=clarification_question,
            confidence=confidence,
            extraction_method="rule_based"
        )

    # --------------------------------------------------
    # CATEGORY DETECTION
    # --------------------------------------------------

    def _detect_category(
        self,
        query: str
    ) -> ProductCategory:

        category_keywords = {

            ProductCategory.SMARTPHONE: [
                "smartphone", "mobile phone", "mobile",
                "phone", "iphone", "android phone"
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
                "headphones", "earphones", "earbuds",
                "headset", "airpods"
            ],

            ProductCategory.CAMERA: [
                "camera", "dslr", "mirrorless camera"
            ],

            ProductCategory.TELEVISION: [
                "television", "smart tv", "tv"
            ],

            ProductCategory.APPLIANCE: [
                "washing machine", "refrigerator",
                "fridge", "microwave", "air conditioner",
                "air cooler", "vacuum cleaner"
            ],

            ProductCategory.FASHION: [
                "clothes", "dress", "shirt", "jeans",
                "shoes", "sneakers", "fashion", "jacket"
            ],

            ProductCategory.BEAUTY: [
                "skincare", "makeup", "beauty",
                "perfume", "cosmetics"
            ],

            ProductCategory.FURNITURE: [
                "sofa", "bed", "chair", "table",
                "furniture", "wardrobe"
            ],

            ProductCategory.ACCESSORY: [
                "charger", "power bank", "keyboard",
                "mouse", "monitor", "computer accessory"
            ]
        }

        for category, keywords in category_keywords.items():

            for keyword in keywords:

                if re.search(
                    r"\b" + re.escape(keyword) + r"\b",
                    query
                ):
                    return category

        return ProductCategory.OTHER

    # --------------------------------------------------
    # BUDGET EXTRACTION
    # --------------------------------------------------

    def _extract_budget(
        self,
        query: str
    ) -> tuple[Decimal | None, Decimal | None]:

        amount_pattern = (
            r"(?:₹|rs\.?\s*)?"
            r"(\d+(?:,\d{3})*(?:\.\d+)?)"
            r"\s*(lakhs?|lacs?|lakh|lac|k)?"
        )

        def convert_amount(
            number: str,
            unit: str | None
        ) -> Decimal:

            value = Decimal(number.replace(",", ""))

            if unit and unit.lower() in [
                "lakh", "lakhs", "lac", "lacs"
            ]:
                value *= Decimal("100000")

            elif unit and unit.lower() == "k":
                value *= Decimal("1000")

            return value

        # Between X and Y
        between_match = re.search(
            r"(?:between|from)\s*"
            + amount_pattern
            + r"\s*(?:and|to|-)\s*"
            + amount_pattern,
            query
        )

        if between_match:

            minimum = convert_amount(
                between_match.group(1),
                between_match.group(2)
            )

            maximum = convert_amount(
                between_match.group(3),
                between_match.group(4)
            )

            return minimum, maximum

        # Under / below / maximum / up to
        maximum_match = re.search(
            r"(?:under|below|less than|up to|within|max(?:imum)?|"
            r"budget of)\s*"
            + amount_pattern,
            query
        )

        if maximum_match:

            maximum = convert_amount(
                maximum_match.group(1),
                maximum_match.group(2)
            )

            return None, maximum

        # Above / over / minimum / at least
        minimum_match = re.search(
            r"(?:above|over|more than|at least|minimum of|"
            r"starting from)\s*"
            + amount_pattern,
            query
        )

        if minimum_match:

            minimum = convert_amount(
                minimum_match.group(1),
                minimum_match.group(2)
            )

            return minimum, None

        return None, None

    # --------------------------------------------------
    # SPECIFICATION EXTRACTION
    # --------------------------------------------------

    def _extract_specifications(
        self,
        query: str
    ) -> tuple[
        list[SpecificationRequirement],
        list[SpecificationRequirement]
    ]:

        required = []
        preferred = []

        # RAM
        ram_matches = re.findall(
            r"(\d+)\s*(?:gb|gigabytes?)\s*ram",
            query
        )

        for value in ram_matches:

            required.append(
                SpecificationRequirement(
                    name="RAM",
                    value=f"{value}GB",
                    comparison="minimum",
                    importance="required"
                )
            )

        # Storage
        storage_matches = re.findall(
            r"(\d+)\s*(tb|gb)\s*(?:ssd|storage|rom)",
            query
        )

        for value, unit in storage_matches:

            required.append(
                SpecificationRequirement(
                    name="Storage",
                    value=f"{value}{unit.upper()}",
                    comparison="minimum",
                    importance="required"
                )
            )

        # Screen size
        screen_matches = re.findall(
            r"(\d+(?:\.\d+)?)\s*(?:inch|inches|in)\b",
            query
        )

        for value in screen_matches:

            preferred.append(
                SpecificationRequirement(
                    name="Screen Size",
                    value=f"{value} inches",
                    comparison="preferred",
                    importance="preferred"
                )
            )

        # Processor
        processor_keywords = [
            "intel i3", "intel i5", "intel i7", "intel i9",
            "core i3", "core i5", "core i7", "core i9",
            "ryzen 3", "ryzen 5", "ryzen 7", "ryzen 9",
            "snapdragon", "apple m1", "apple m2",
            "apple m3", "apple m4"
        ]

        for processor in processor_keywords:

            if processor in query:

                required.append(
                    SpecificationRequirement(
                        name="Processor",
                        value=processor.upper(),
                        comparison="preferred",
                        importance="preferred"
                    )
                )

        # Graphics
        graphics_keywords = [
            "dedicated graphics",
            "good graphics card",
            "rtx",
            "gtx",
            "graphics card"
        ]

        for keyword in graphics_keywords:

            if keyword in query:

                required.append(
                    SpecificationRequirement(
                        name="Graphics",
                        value=keyword,
                        comparison="preferred",
                        importance="required"
                    )
                )

                break

        # Battery
        if "long battery life" in query or "good battery" in query:

            preferred.append(
                SpecificationRequirement(
                    name="Battery",
                    value="Long battery life",
                    comparison="preferred",
                    importance="preferred"
                )
            )

        # Camera
        if "good camera" in query or "excellent camera" in query:

            preferred.append(
                SpecificationRequirement(
                    name="Camera",
                    value="Good camera quality",
                    comparison="preferred",
                    importance="preferred"
                )
            )

        return required, preferred

    # --------------------------------------------------
    # INTENDED USAGE
    # --------------------------------------------------

    def _extract_usage(
        self,
        query: str
    ) -> list[str]:

        usage_keywords = [
            "programming",
            "coding",
            "gaming",
            "video editing",
            "photo editing",
            "office work",
            "student use",
            "studying",
            "business",
            "travel",
            "photography",
            "content creation",
            "daily use",
            "professional work"
        ]

        return [
            usage for usage in usage_keywords
            if usage in query
        ]

    # --------------------------------------------------
    # BRAND EXTRACTION
    # --------------------------------------------------

    def _extract_brands(
        self,
        query: str
    ) -> list[str]:

        brands = [
            "apple", "samsung", "oneplus", "xiaomi",
            "redmi", "realme", "vivo", "oppo",
            "motorola", "google", "pixel",
            "dell", "hp", "lenovo", "asus",
            "acer", "msi", "boat", "sony",
            "jbl", "lg", "canon", "nikon"
        ]

        return [
            brand.title()
            for brand in brands
            if re.search(
                r"\b" + re.escape(brand) + r"\b",
                query
            )
        ]

    # --------------------------------------------------
    # FEATURE EXTRACTION
    # --------------------------------------------------

    def _extract_features(
        self,
        query: str
    ) -> list[str]:

        feature_keywords = [
            "noise cancellation",
            "water resistant",
            "wireless",
            "fast charging",
            "fingerprint sensor",
            "face unlock",
            "amoled display",
            "oled display",
            "high refresh rate",
            "lightweight",
            "portable",
            "touchscreen",
            "backlit keyboard"
        ]

        return [
            feature for feature in feature_keywords
            if feature in query
        ]

    # --------------------------------------------------
    # CONFIDENCE VALIDATION
    # --------------------------------------------------

    @staticmethod
    def _safe_confidence(
        value: Any
    ) -> float:

        try:
            return max(0.0, min(1.0, float(value)))

        except (TypeError, ValueError):
            return 0.0
