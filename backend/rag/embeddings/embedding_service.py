from sentence_transformers import SentenceTransformer
from services.config import config
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self):
        # Lazy — model loads on first use, not at import time
        self._model = None

    def _get_model(self):
        if self._model is None:
            logger.info(f"Loading embedding model: {config.EMBEDDING_MODEL}")
            self._model = SentenceTransformer(config.EMBEDDING_MODEL)
            logger.info("Embedding model loaded.")
        return self._model

    def generate_embedding(self, text: str):
        return self._get_model().encode(text).tolist()

    def generate_embeddings_batch(self, texts: list):
        return self._get_model().encode(texts).tolist()


embedding_service = EmbeddingService()
