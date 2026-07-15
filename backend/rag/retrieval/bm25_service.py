"""
BM25 Retrieval Service
Production-grade BM25 using rank_bm25 with incremental index updates.
Supports in-memory indexing with serialization to disk for persistence.
"""
import json
import logging
import math
import os
import pickle
import re
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

BM25_INDEX_PATH = os.getenv("BM25_INDEX_PATH", "./bm25_index.pkl")

# ── Simple tokenizer for legal text ──────────────────────────────────────────

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "can", "it", "its", "that",
    "this", "these", "those", "i", "we", "you", "he", "she", "they",
}


def _tokenize(text: str) -> List[str]:
    """Lowercase, remove punctuation, filter stopwords."""
    tokens = re.findall(r"\b[a-z0-9]+\b", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


# ── BM25 implementation (no extra library needed) ─────────────────────────────

class BM25Index:
    """
    Pure-Python BM25 (BM25Okapi variant).
    k1=1.5, b=0.75 — tuned for legal corpora.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_tokens: List[List[str]] = []
        self.documents: List[str] = []
        self.metadatas: List[Dict] = []
        self.idf: Dict[str, float] = {}
        self.avgdl: float = 0.0
        self._built = False

    # ── Build / update ────────────────────────────────────────────────────────
    def add_documents(self, documents: List[str], metadatas: Optional[List[Dict]] = None):
        """Append documents and rebuild IDF."""
        if metadatas is None:
            metadatas = [{} for _ in documents]
        for doc, meta in zip(documents, metadatas):
            self.corpus_tokens.append(_tokenize(doc))
            self.documents.append(doc)
            self.metadatas.append(meta)
        self._build_idf()
        logger.info(f"[BM25] Index now contains {len(self.documents)} documents")

    def _build_idf(self):
        """Compute IDF for all terms."""
        n = len(self.corpus_tokens)
        if n == 0:
            return
        df: Dict[str, int] = {}
        total_len = 0
        for tokens in self.corpus_tokens:
            total_len += len(tokens)
            for term in set(tokens):
                df[term] = df.get(term, 0) + 1
        self.avgdl = total_len / n if n else 1.0
        self.idf = {
            term: math.log((n - freq + 0.5) / (freq + 0.5) + 1)
            for term, freq in df.items()
        }
        self._built = True

    # ── Search ────────────────────────────────────────────────────────────────
    def search(self, query: str, top_k: int = 10) -> List[Tuple[int, float, str, Dict]]:
        """
        Returns list of (index, score, document, metadata) sorted by score desc.
        """
        if not self._built or not self.documents:
            return []

        query_tokens = _tokenize(query)
        scores = [0.0] * len(self.corpus_tokens)

        for term in query_tokens:
            idf = self.idf.get(term, 0.0)
            if idf == 0:
                continue
            for i, tokens in enumerate(self.corpus_tokens):
                tf = tokens.count(term)
                dl = len(tokens)
                denom = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                scores[i] += idf * (tf * (self.k1 + 1)) / denom

        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        return [
            (idx, score, self.documents[idx], self.metadatas[idx])
            for idx, score in ranked[:top_k]
            if score > 0
        ]

    # ── Persistence ───────────────────────────────────────────────────────────
    def save(self, path: str = BM25_INDEX_PATH):
        with open(path, "wb") as f:
            pickle.dump(self, f)
        logger.info(f"[BM25] Index saved to {path}")

    @staticmethod
    def load(path: str = BM25_INDEX_PATH) -> Optional["BM25Index"]:
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as f:
                index = pickle.load(f)
            logger.info(f"[BM25] Index loaded from {path} ({len(index.documents)} docs)")
            return index
        except Exception as e:
            logger.warning(f"[BM25] Could not load index: {e}")
            return None


class BM25Service:
    """Thin wrapper that manages the BM25 index lifecycle."""

    def __init__(self):
        self._index: Optional[BM25Index] = None

    def _get_index(self) -> BM25Index:
        if self._index is None:
            loaded = BM25Index.load()
            self._index = loaded if loaded else BM25Index()
        return self._index

    def add_documents(self, documents: List[str], metadatas: Optional[List[Dict]] = None):
        idx = self._get_index()
        idx.add_documents(documents, metadatas)
        idx.save()

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        idx = self._get_index()
        raw = idx.search(query, top_k)
        return [
            {
                "document": doc,
                "metadata": meta,
                "bm25_score": score,
                "rank": rank + 1,
            }
            for rank, (_, score, doc, meta) in enumerate(raw)
        ]

    @property
    def document_count(self) -> int:
        return len(self._get_index().documents)


bm25_service = BM25Service()
