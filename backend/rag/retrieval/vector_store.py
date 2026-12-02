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
        """Add documents to ChromaDB, refreshing metadata on exact duplicates."""
        col = self._get_collection()
        new_embeddings, new_documents, new_metadatas, new_ids = [], [], [], []

        for emb, doc, meta in zip(embeddings, documents, metadatas):
            existing = self._get_exact_document(doc)
            if existing:
                existing_id, existing_metadata = existing
                merged_metadata = {**(existing_metadata or {}), **(meta or {})}
                if merged_metadata != (existing_metadata or {}):
                    col.update(ids=[existing_id], metadatas=[merged_metadata])
                continue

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

    def _get_exact_document(self, text: str):
        """Return an existing exact document id and metadata, if present."""
        try:
            col = self._get_collection()
            snippet = text[:200].strip()
            if not snippet:
                return None
            existing = col.get(
                where_document={"$contains": snippet[:80]},
                include=["documents", "metadatas"],
            )
            for doc_id, document, metadata in zip(
                existing.get("ids", []),
                existing.get("documents", []),
                existing.get("metadatas", []),
            ):
                if document == text:
                    return doc_id, metadata
        except Exception:
            pass
        return None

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
        return self._get_exact_document(text) is not None

    def get_collection_count(self):
        return self._get_collection().count()

    def get_all_documents(self):
        """Return the persisted corpus for offline retrieval evaluation."""
        col = self._get_collection()
        if col.count() == 0:
            return {"ids": [], "documents": [], "metadatas": []}
        try:
            return col.get(include=["documents", "metadatas"])
        except Exception as e:
            logger.error(f"ChromaDB corpus read error: {e}")
            return {"ids": [], "documents": [], "metadatas": []}

    def get_documents_by_case_names(self, case_names):
        """Return every stored chunk for the supplied live-judgment titles."""
        names = [str(name) for name in case_names if name]
        if not names:
            return {"documents": [], "metadatas": []}
        try:
            return self._get_collection().get(
                where={"case_name": {"$in": names}},
                include=["documents", "metadatas"],
            )
        except Exception as e:
            logger.error(f"ChromaDB case-title lookup error: {e}")
            return {"documents": [], "metadatas": []}


vector_store = VectorStore()
