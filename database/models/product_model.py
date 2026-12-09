
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Text,
    Numeric,
    Integer,
    Float,
    Boolean,
    DateTime,
    JSON,
    Index,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from database.connection import Base


class ProductModel(Base):

    __tablename__ = "products"

    # A product is uniquely identified by its platform and product ID.
    __table_args__ = (
        UniqueConstraint(
            "source",
            "product_id",
            name="uq_product_source_product_id"
        ),
        Index(
            "ix_products_category_price",
            "category",
            "price"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    product_id: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    brand: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    category: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True
    )

    variant: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True
    )

    price: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    original_price: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        default="INR",
        nullable=False
    )

    image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    product_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    specifications: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    availability: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True
    )

    rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    review_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    seller_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
