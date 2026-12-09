
from pathlib import Path

import chromadb

from rag.embedding_service import EmbeddingService


BASE_DIR = Path(__file__).resolve().parent.parent
VECTORSTORE_DIR = BASE_DIR / "vectorstore"


class ProductVectorStore:
    """
    Stores product embeddings in ChromaDB
    and retrieves semantically similar products.
    """

    COLLECTION_NAME = "shopmind_products"

    def __init__(self, embedding_service=None):

        self.embedding_service = (
            embedding_service or EmbeddingService()
        )

        self.client = chromadb.PersistentClient(
            path=str(VECTORSTORE_DIR)
        )

        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    @staticmethod
    def _product_document(product):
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

    def upsert_product(self, product):

        document = self._product_document(product)

        embedding = self.embedding_service.generate_embedding(
            document
        )

        self.collection.upsert(
            ids=[f"{product.source.value}:{product.product_id}"],
            documents=[document],
            embeddings=[embedding],
            metadatas=[{
                "product_id": product.product_id,
                "name": product.name,
                "brand": product.brand or "",
                "category": product.category or "",
                "source": product.source.value,
                "price": float(product.price) if product.price is not None else -1.0,
                "product_url": product.product_url
            }]
        )

    def search(self, query: str, limit: int = 10):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if limit < 1:
            raise ValueError("Search limit must be greater than zero.")

        if self.collection.count() == 0:
            return []

        query_embedding = self.embedding_service.generate_embedding(
            query
        )

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(limit, self.collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        matches = []

        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for product_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            matches.append({
                "vector_id": product_id,
                "document": document,
                "metadata": metadata,
                "distance": distance
            })

        return matches

    def delete_product(self, source: str, product_id: str):

        self.collection.delete(
            ids=[f"{source}:{product_id}"]
        )

    def count(self):
        return self.collection.count()
