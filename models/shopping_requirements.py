
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


# --------------------------------------------------
# PRODUCT CATEGORY
# --------------------------------------------------

class ProductCategory(str, Enum):
    SMARTPHONE = "smartphone"
    LAPTOP = "laptop"
    TABLET = "tablet"
    DESKTOP = "desktop"
    SMARTWATCH = "smartwatch"
    HEADPHONES = "headphones"
    CAMERA = "camera"
    TELEVISION = "television"
    APPLIANCE = "home_appliance"
    FASHION = "fashion"
    BEAUTY = "beauty"
    FURNITURE = "furniture"
    ACCESSORY = "accessory"
    OTHER = "other"


# --------------------------------------------------
# SPECIFICATION REQUIREMENT
# --------------------------------------------------

class SpecificationRequirement(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str = Field(
        min_length=1,
        description="Specification name, such as RAM or storage"
    )

    value: str = Field(
        min_length=1,
        description="Required specification value"
    )

    comparison: str | None = Field(
        default=None,
        description="Comparison type: minimum, maximum, exact or preferred"
    )

    importance: str = Field(
        default="required",
        description="Whether the specification is required or preferred"
    )


# --------------------------------------------------
# SHOPPING REQUIREMENTS
# --------------------------------------------------

class ShoppingRequirements(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra="forbid"
    )

    # Original customer request
    original_query: str = Field(
        min_length=2,
        max_length=2000
    )

    # Product information
    category: ProductCategory = ProductCategory.OTHER

    category_description: str | None = None

    # Budget information
    min_budget: Decimal | None = Field(
        default=None,
        ge=0
    )

    max_budget: Decimal | None = Field(
        default=None,
        ge=0
    )

    currency: str = "INR"

    # Customer requirements
    intended_usage: list[str] = Field(
        default_factory=list
    )

    required_specifications: list[SpecificationRequirement] = Field(
        default_factory=list
    )

    preferred_specifications: list[SpecificationRequirement] = Field(
        default_factory=list
    )

    # Brand preferences
    preferred_brands: list[str] = Field(
        default_factory=list
    )

    excluded_brands: list[str] = Field(
        default_factory=list
    )

    # Additional preferences
    preferred_features: list[str] = Field(
        default_factory=list
    )

    excluded_features: list[str] = Field(
        default_factory=list
    )

    # Result preferences
    sort_preference: str | None = None

    result_limit: int = Field(
        default=20,
        ge=1,
        le=50
    )

    # Additional information
    additional_notes: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_budget(self):

        if (
            self.min_budget is not None
            and self.max_budget is not None
            and self.min_budget > self.max_budget
        ):
            raise ValueError(
                "Minimum budget cannot be greater than maximum budget."
            )

        return self


# --------------------------------------------------
# PARSER RESPONSE
# --------------------------------------------------

class RequirementParsingResponse(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    success: bool

    requirements: ShoppingRequirements | None = None

    clarification_needed: bool = False

    clarification_question: str | None = None

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0
    )

    extraction_method: str = "pending"

    error_message: str | None = None
