
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict

from models.shopping_requirements import ShoppingRequirements


# --------------------------------------------------
# SHOPPING WEBSITE ENUMERATION
# --------------------------------------------------

class ProductSource(str, Enum):

    AMAZON = "Amazon India"
    FLIPKART = "Flipkart"
    CROMA = "Croma"
    RELIANCE_DIGITAL = "Reliance Digital"
    MEESHO = "Meesho"
    MYNTRA = "Myntra"
    GOOGLE_SHOPPING = "Google Shopping"


# --------------------------------------------------
# PRODUCT DATA MODEL
# --------------------------------------------------

class Product(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )

    product_id: str

    name: str

    brand: str | None = None

    description: str | None = None

    category: str | None = None

    variant: str | None = None

    price: Decimal | None = Field(
        default=None,
        ge=0
    )

    original_price: Decimal | None = Field(
        default=None,
        ge=0
    )

    currency: str = "INR"

    image_url: str | None = None

    product_url: str

    source: ProductSource

    specifications: dict[str, str] = Field(
        default_factory=dict
    )

    availability: bool | None = None

    rating: float | None = Field(
        default=None,
        ge=0,
        le=5
    )

    review_count: int | None = Field(
        default=None,
        ge=0
    )

    seller_name: str | None = None

    retrieved_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


# --------------------------------------------------
# PRODUCT SEARCH REQUEST MODEL
# --------------------------------------------------

class ProductSearchRequest(BaseModel):

    query: str = Field(
        min_length=2,
        max_length=500
    )

    min_price: Decimal | None = Field(
        default=None,
        ge=0
    )

    max_price: Decimal | None = Field(
        default=None,
        ge=0
    )

    sources: list[ProductSource] = Field(
        default_factory=lambda: list(ProductSource)
    )

    limit: int = Field(
        default=20,
        ge=1,
        le=50
    )

    # Structured requirements extracted by the AI parser.
    requirements: ShoppingRequirements | None = None
