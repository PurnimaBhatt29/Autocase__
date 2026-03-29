import chromadb
from services.config import config
import uuid
import logging

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        try:
            # Use PersistentClient so data actually saves to disk across restarts
            self.client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
            self.collection = self.client.get_or_create_collection(
                name="legal_documents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"ChromaDB initialized. Collection count: {self.collection.count()}")
        except Exception as e:
            logger.error(f"ChromaDB init error: {e}")
            raise

    def add_documents(self, embeddings, documents, metadatas):
        """Add documents to ChromaDB, skipping duplicates."""
        new_embeddings = []
        new_documents = []
        new_metadatas = []
        new_ids = []

        for emb, doc, meta in zip(embeddings, documents, metadatas):
            if not self.document_exists(doc):
                new_embeddings.append(emb)
                new_documents.append(doc)
                new_metadatas.append(meta)
                new_ids.append(str(uuid.uuid4()))

        if new_documents:
            self.collection.add(
                embeddings=new_embeddings,
                documents=new_documents,
                metadatas=new_metadatas,
                ids=new_ids
            )
            logger.info(f"Added {len(new_documents)} new documents to ChromaDB (skipped {len(documents) - len(new_documents)} duplicates)")
        else:
            logger.info("All documents already exist in ChromaDB — skipped.")

        return new_ids

    def search(self, query_embedding, top_k=5):
        """Search ChromaDB safely, returning empty results if collection is too small."""
        count = self.collection.count()
        if count == 0:
            logger.info("ChromaDB collection is empty — skipping search.")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        # Don't request more results than documents available
        safe_k = min(top_k, count)

        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=safe_k,
                include=["documents", "metadatas", "distances"]
            )
            return results
        except Exception as e:
            logger.error(f"ChromaDB search error: {e}")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

    def document_exists(self, text: str) -> bool:
        """Check if a document with very similar content already exists (first 200 chars)."""
        try:
            snippet = text[:200].strip()
            existing = self.collection.get(where_document={"$contains": snippet[:80]})
            return len(existing["documents"]) > 0
        except Exception:
            return False

    def get_collection_count(self):
        return self.collection.count()

vector_store = VectorStore()
