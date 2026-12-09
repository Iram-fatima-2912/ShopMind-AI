
from datetime import datetime, timezone

from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from database.models import ProductModel
from models.product import Product


class ProductRepository:
    """
    Handles product database operations.

    Product identity:
        source + product_id
    """

    def __init__(self, db: Session):
        self.db = db

    # --------------------------------------------------
    # CONVERT PYDANTIC PRODUCT TO DATABASE DATA
    # --------------------------------------------------

    @staticmethod
    def product_to_dict(product: Product) -> dict:

        return {
            "product_id": product.product_id,
            "name": product.name,
            "brand": product.brand,
            "description": product.description,
            "category": product.category,
            "variant": product.variant,
            "price": product.price,
            "original_price": product.original_price,
            "currency": product.currency,
            "image_url": product.image_url,
            "product_url": product.product_url,
            "source": product.source.value,
            "specifications": product.specifications,
            "availability": product.availability,
            "rating": product.rating,
            "review_count": product.review_count,
            "seller_name": product.seller_name,
            "retrieved_at": product.retrieved_at
        }

    # --------------------------------------------------
    # CREATE PRODUCT
    # --------------------------------------------------

    def create(self, product_data: dict) -> ProductModel:

        product = ProductModel(**product_data)

        try:
            self.db.add(product)
            self.db.commit()
            self.db.refresh(product)

            return product

        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------
    # SAVE OR UPDATE PRODUCT
    # --------------------------------------------------

    def upsert(self, product: Product) -> ProductModel:

        product_data = self.product_to_dict(product)

        existing = self.get_by_product_id(
            product.product_id,
            product.source.value
        )

        if existing is None:

            return self.create(product_data)

        update_data = product_data.copy()

        return self.update(
            product.product_id,
            product.source.value,
            update_data
        )

    # --------------------------------------------------
    # GET BY DATABASE ID
    # --------------------------------------------------

    def get_by_id(self, database_id: int):

        return self.db.get(ProductModel, database_id)

    # --------------------------------------------------
    # GET BY PLATFORM + PRODUCT ID
    # --------------------------------------------------

    def get_by_product_id(
        self,
        product_id: str,
        source: str
    ):

        statement = select(ProductModel).where(
            ProductModel.product_id == product_id,
            ProductModel.source == source
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    # --------------------------------------------------
    # GET ALL PRODUCTS
    # --------------------------------------------------

    def get_all(
        self,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0
    ):

        statement = select(ProductModel)

        if active_only:
            statement = statement.where(
                ProductModel.is_active.is_(True)
            )

        statement = (
            statement
            .order_by(ProductModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.execute(statement).scalars().all()
        )

    # --------------------------------------------------
    # SEARCH PRODUCTS
    # --------------------------------------------------

    def search(
        self,
        query: str,
        limit: int = 50
    ):

        search_term = f"%{query.strip()}%"

        statement = select(ProductModel).where(
            ProductModel.is_active.is_(True),
            or_(
                ProductModel.name.ilike(search_term),
                ProductModel.brand.ilike(search_term),
                ProductModel.category.ilike(search_term),
                ProductModel.description.ilike(search_term)
            )
        ).limit(limit)

        return list(
            self.db.execute(statement).scalars().all()
        )

    # --------------------------------------------------
    # UPDATE PRODUCT
    # --------------------------------------------------

    def update(
        self,
        product_id: str,
        source: str,
        update_data: dict
    ):

        product = self.get_by_product_id(
            product_id,
            source
        )

        if product is None:
            return None

        allowed_fields = {
            "name",
            "brand",
            "description",
            "category",
            "variant",
            "price",
            "original_price",
            "currency",
            "image_url",
            "product_url",
            "specifications",
            "availability",
            "rating",
            "review_count",
            "seller_name",
            "is_active",
            "retrieved_at"
        }

        try:
            for field, value in update_data.items():

                if field in allowed_fields:
                    setattr(product, field, value)

            product.updated_at = datetime.now(timezone.utc)

            self.db.commit()
            self.db.refresh(product)

            return product

        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------
    # DEACTIVATE PRODUCT
    # --------------------------------------------------

    def deactivate(
        self,
        product_id: str,
        source: str
    ):

        product = self.get_by_product_id(
            product_id,
            source
        )

        if product is None:
            return False

        product.is_active = False

        self.db.commit()

        return True

    # --------------------------------------------------
    # DELETE PRODUCT
    # --------------------------------------------------

    def delete(
        self,
        product_id: str,
        source: str
    ):

        product = self.get_by_product_id(
            product_id,
            source
        )

        if product is None:
            return False

        self.db.delete(product)
        self.db.commit()

        return True

    # --------------------------------------------------
    # COUNT PRODUCTS
    # --------------------------------------------------

    def count(self, active_only: bool = True):

        statement = select(
            func.count()
        ).select_from(ProductModel)

        if active_only:
            statement = statement.where(
                ProductModel.is_active.is_(True)
            )

        return self.db.execute(
            statement
        ).scalar_one()
