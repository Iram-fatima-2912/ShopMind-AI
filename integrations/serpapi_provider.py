
import asyncio
import hashlib
import os
import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

import requests

from integrations.base import BaseShoppingProvider
from models.product import Product, ProductSearchRequest, ProductSource


class SerpApiShoppingProvider(BaseShoppingProvider):

    source = ProductSource.GOOGLE_SHOPPING

    API_URL = "https://serpapi.com/search.json"
    TIMEOUT = 30

    CONDITION_PATTERN = re.compile(
        r"\b(refurbished|renewed|pre[- ]owned|second[- ]hand|"
        r"used|open[- ]box|reconditioned)\b",
        re.IGNORECASE
    )

    def __init__(self):
        self.api_key = os.getenv("SERPAPI_API_KEY")

        if not self.api_key:
            raise RuntimeError(
                "SERPAPI_API_KEY is missing from environment variables."
            )

    @staticmethod
    def _decimal(value):
        if value is None:
            return None

        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            return None

    @staticmethod
    def _valid_url(value):
        if not isinstance(value, str):
            return False

        parsed = urlparse(value)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
        )

    @staticmethod
    def _product_id(item, title, seller, product_url):
        product_id = item.get("product_id")

        if product_id:
            return str(product_id)

        identity = f"{title}|{seller}|{product_url}"

        return hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()[:24]

    @staticmethod
    def _allows_used_products(query):
        return bool(
            SerpApiShoppingProvider.CONDITION_PATTERN.search(query)
        )

    def _is_condition_allowed(self, title, description, query):
        # Explicit used/refurbished searches may include these products.
        if self._allows_used_products(query):
            return True

        text = f"{title or ''} {description or ''}"

        return not bool(
            self.CONDITION_PATTERN.search(text)
        )

    def _fetch_product_details(self, product_id):
        if not product_id:
            return {}

        try:
            response = requests.get(
                self.API_URL,
                params={
                    "engine": "google_product",
                    "product_id": product_id,
                    "api_key": self.api_key,
                    "gl": "in",
                    "hl": "en"
                },
                timeout=self.TIMEOUT
            )

            response.raise_for_status()

            data = response.json()

            if data.get("error"):
                return {}

            return data.get("product_results") or {}

        except (requests.RequestException, ValueError) as error:
            print(
                f"Product detail lookup failed for {product_id}: {error}"
            )
            return {}

    @staticmethod
    def _normalize_specification_name(name):
        name = str(name).strip().lower()

        aliases = {
            "installed memory": "RAM",
            "memory": "RAM",
            "ram": "RAM",
            "drive capacity": "Storage",
            "storage capacity": "Storage",
            "storage": "Storage",
            "screen size": "Screen Size",
            "processor": "Processor",
            "processor model": "Processor",
            "processor speed": "Processor Speed",
            "resolution": "Resolution",
            "brand": "Brand",
            "operating system": "Operating System",
            "graphics processor": "Graphics",
            "drive type": "Drive Type",
            "number of cores": "CPU Cores",
            "weight": "Weight",
            "battery life": "Battery Life"
        }

        return aliases.get(name, name.replace("_", " ").title())

    def _extract_specifications(self, details):
        specifications = {}

        attributes = details.get("product_attributes", [])

        if isinstance(attributes, list):
            for attribute in attributes:
                if not isinstance(attribute, dict):
                    continue

                name = attribute.get("name")
                value = attribute.get("value")

                if name and value:
                    normalized_name = (
                        self._normalize_specification_name(name)
                    )

                    specifications[normalized_name] = str(value).strip()

        about = details.get("about_the_product") or {}

        if isinstance(about, dict):
            features = about.get("features", [])

            if isinstance(features, list):
                for feature in features:
                    if not isinstance(feature, dict):
                        continue

                    name = feature.get("title")
                    value = feature.get("value")

                    if name and value:
                        normalized_name = (
                            self._normalize_specification_name(name)
                        )

                        specifications.setdefault(
                            normalized_name,
                            str(value).strip()
                        )

        return specifications

    def _search_sync(self, request):

        params = {
            "engine": "google_shopping",
            "q": request.query,
            "api_key": self.api_key,
            "gl": "in",
            "hl": "en",
        }

        response = requests.get(
            self.API_URL,
            params=params,
            timeout=self.TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        if data.get("error"):
            raise RuntimeError(data["error"])

        results = data.get("shopping_results", [])

        products = []

        for item in results:

            title = item.get("title")

            if not title:
                continue

            seller = item.get("source")

            product_url = (
                item.get("link")
                or item.get("product_link")
            )

            if not self._valid_url(product_url):
                continue

            price = self._decimal(
                item.get("extracted_price")
            )

            original_price = self._decimal(
                item.get("extracted_old_price")
            )

            if (
                original_price is not None
                and price is not None
                and original_price <= price
            ):
                original_price = None

            product_id = self._product_id(
                item,
                title,
                seller,
                product_url
            )

            rating = item.get("rating")

            try:
                rating = (
                    float(rating)
                    if rating is not None
                    else None
                )
            except (TypeError, ValueError):
                rating = None

            review_count = item.get("reviews")

            try:
                review_count = (
                    int(review_count)
                    if review_count is not None
                    else None
                )
            except (TypeError, ValueError):
                review_count = None

            category = None

            if request.requirements and request.requirements.category:
                category = request.requirements.category.value

            details = self._fetch_product_details(
                item.get("product_id")
            )

            specifications = self._extract_specifications(
                details
            )

            about = details.get("about_the_product") or {}

            description = (
                about.get("description")
                if isinstance(about, dict)
                else None
            )

            if not description:
                description = item.get("snippet")

            # Exclude used/refurbished products by default.
            if not self._is_condition_allowed(
                title,
                description,
                request.query
            ):
                continue

            thumbnails = details.get("thumbnails") or []

            image_url = (
                item.get("thumbnail")
                or (
                    thumbnails[0]
                    if thumbnails
                    else None
                )
            )

            product = Product(
                product_id=product_id,
                name=title,
                description=description,
                category=category,
                price=price,
                original_price=original_price,
                currency="INR",
                image_url=image_url,
                product_url=product_url,
                source=self.source,
                availability=None,
                rating=rating,
                review_count=review_count,
                seller_name=seller,
                specifications=specifications
            )

            products.append(product)

            if len(products) >= request.limit:
                break

        return products

    async def search(
        self,
        request: ProductSearchRequest
    ) -> list[Product]:

        return await asyncio.to_thread(
            self._search_sync,
            request
        )
