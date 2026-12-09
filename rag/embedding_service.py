
from functools import lru_cache

from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def load_embedding_model(model_name: str):
    """Load the embedding model once and reuse it."""
    return SentenceTransformer(model_name)


class EmbeddingService:
    """
    Converts product information and search queries
    into semantic vector embeddings.
    """

    MODEL_NAME = "all-MiniLM-L6-v2"

    def __init__(self):
        self.model = load_embedding_model(self.MODEL_NAME)

    def generate_embedding(self, text: str) -> list[float]:

        if not text or not text.strip():
            raise ValueError("Text cannot be empty.")

        embedding = self.model.encode(
            text.strip(),
            normalize_embeddings=True
        )

        return embedding.tolist()

    def generate_embeddings(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        cleaned_texts = [text.strip() for text in texts]

        if any(not text for text in cleaned_texts):
            raise ValueError("Texts cannot contain empty values.")

        embeddings = self.model.encode(
            cleaned_texts,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        return embeddings.tolist()
