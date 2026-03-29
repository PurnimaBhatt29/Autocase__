from sentence_transformers import SentenceTransformer
from services.config import config

class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer(config.EMBEDDING_MODEL)
    
    def generate_embedding(self, text: str):
        return self.model.encode(text).tolist()
    
    def generate_embeddings_batch(self, texts: list):
        return self.model.encode(texts).tolist()

embedding_service = EmbeddingService()
