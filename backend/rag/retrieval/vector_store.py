import chromadb
from services.config import config
import uuid
import logging

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self):
        # Lazy — ChromaDB initializes on first use, not at import time
        self._client = None
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            logger.info("Initializing ChromaDB...")
            self._client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
            self._collection = self._client.get_or_create_collection(
                name="legal_documents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"ChromaDB ready. Documents: {self._collection.count()}")
        return self._collection

    @property
    def collection(self):
        return self._get_collection()

    def add_documents(self, embeddings, documents, metadatas):
        """Add documents to ChromaDB, skipping duplicates."""
        col = self._get_collection()
        new_embeddings, new_documents, new_metadatas, new_ids = [], [], [], []

        for emb, doc, meta in zip(embeddings, documents, metadatas):
            if not self.document_exists(doc):
                new_embeddings.append(emb)
                new_documents.append(doc)
                new_metadatas.append(meta)
                new_ids.append(str(uuid.uuid4()))

        if new_documents:
            col.add(
                embeddings=new_embeddings,
                documents=new_documents,
                metadatas=new_metadatas,
                ids=new_ids
            )
            logger.info(f"Added {len(new_documents)} new documents (skipped {len(documents) - len(new_documents)} duplicates)")
        else:
            logger.info("All documents already exist in ChromaDB — skipped.")

        return new_ids

    def search(self, query_embedding, top_k=5):
        """Search ChromaDB safely."""
        col = self._get_collection()
        count = col.count()
        if count == 0:
            logger.info("ChromaDB collection is empty — skipping search.")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        safe_k = min(top_k, count)
        try:
            return col.query(
                query_embeddings=[query_embedding],
                n_results=safe_k,
                include=["documents", "metadatas", "distances"]
            )
        except Exception as e:
            logger.error(f"ChromaDB search error: {e}")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

    def document_exists(self, text: str) -> bool:
        """Check if similar content already exists."""
        try:
            col = self._get_collection()
            snippet = text[:200].strip()
            existing = col.get(where_document={"$contains": snippet[:80]})
            return len(existing["documents"]) > 0
        except Exception:
            return False

    def get_collection_count(self):
        return self._get_collection().count()


vector_store = VectorStore()
