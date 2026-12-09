
from database.connection import SessionLocal
from database.models import ProductModel
from rag.vector_store import ProductVectorStore


class RAGService:
    """
    Synchronizes SQLite products with ChromaDB
    and provides semantic product retrieval.
    """

    def __init__(self, vector_store=None):
        self.vector_store = vector_store or ProductVectorStore()

    @staticmethod
    def _to_product_text(product):
        specifications = product.specifications or {}

        specs_text = ", ".join(
            f"{key}: {value}"
            for key, value in specifications.items()
        )

        return " ".join(
            str(value)
            for value in [
                product.name,
                product.brand or "",
                product.category or "",
                product.description or "",
                product.variant or "",
                specs_text
            ]
            if value
        )

    def index_product(self, product):
        self.vector_store.upsert_product(product)

    def sync_database(self):
        db = SessionLocal()

        indexed = 0
        failed = 0

        try:
            products = (
                db.query(ProductModel)
                .filter(ProductModel.is_active.is_(True))
                .all()
            )

            for product in products:
                try:
                    self.vector_store.collection.upsert(
                        ids=[
                            f"{product.source}:{product.product_id}"
                        ],
                        documents=[
                            self._to_product_text(product)
                        ],
                        embeddings=[
                            self.vector_store.embedding_service.generate_embedding(
                                self._to_product_text(product)
                            )
                        ],
                        metadatas=[{
                            "product_id": product.product_id,
                            "name": product.name,
                            "brand": product.brand or "",
                            "category": product.category or "",
                            "source": product.source,
                            "price": (
                                float(product.price)
                                if product.price is not None
                                else -1.0
                            ),
                            "product_url": product.product_url
                        }]
                    )

                    indexed += 1

                except Exception as error:
                    failed += 1
                    print(
                        f"Failed to index {product.product_id}: {error}"
                    )

            return {
                "database_products": len(products),
                "indexed": indexed,
                "failed": failed,
                "vector_count": self.vector_store.count()
            }

        finally:
            db.close()

    def semantic_search(self, query: str, limit: int = 10):
        return self.vector_store.search(query, limit)

    def remove_product(self, source: str, product_id: str):
        self.vector_store.delete_product(source, product_id)
