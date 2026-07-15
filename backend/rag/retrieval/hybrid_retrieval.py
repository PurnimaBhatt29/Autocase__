"""
Hybrid Retrieval Service
Combines dense (vector) + sparse (BM25) retrieval with Reciprocal Rank Fusion (RRF)
and a lightweight reranking step.

Flow:
  Query
    ├─ BM25 Retrieval  (sparse)
    ├─ Vector Search   (dense, existing ChromaDB)
    ↓
  RRF Fusion
    ↓
  Quality Filter + Dedup
    ↓
  Cross-Encoder Rerank (or score-based fallback)
    ↓
  Top-K Chunks (with per-chunk metadata scores)
"""
import logging
import re
from typing import List, Dict, Tuple, Optional

from rag.retrieval.bm25_service import bm25_service
from rag.retrieval.vector_store import vector_store
from rag.embeddings.embedding_service import embedding_service

logger = logging.getLogger(__name__)

# ── RRF constant (60 is the standard default) ────────────────────────────────
RRF_K = 60

# ── Minimum combined score to include a chunk ─────────────────────────────────
MIN_QUALITY_SCORE = 0.0

# ── Maximum repeated content ratio to flag as duplicate ───────────────────────
DEDUP_RATIO_THRESHOLD = 0.85


def _rrf_score(rank: int, k: int = RRF_K) -> float:
    return 1.0 / (k + rank)


def _cosine_similarity_approx(a: str, b: str) -> float:
    """
    Approximate cosine via token overlap (no torch needed).
    Used for deduplication check only — not for ranking.
    """
    set_a = set(re.findall(r"\w+", a.lower()))
    set_b = set(re.findall(r"\w+", b.lower()))
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / max(len(set_a), len(set_b))


def _deduplicate(candidates: List[Dict]) -> List[Dict]:
    """Remove near-duplicate chunks based on token overlap."""
    unique: List[Dict] = []
    for cand in candidates:
        is_dup = False
        for kept in unique:
            sim = _cosine_similarity_approx(cand["document"], kept["document"])
            if sim >= DEDUP_RATIO_THRESHOLD:
                is_dup = True
                break
        if not is_dup:
            unique.append(cand)
    return unique


def _quality_filter(candidates: List[Dict]) -> List[Dict]:
    """
    Remove noisy or irrelevant chunks.
    Criteria:
    - Minimum 50 characters of substantive text
    - Must not be just whitespace / boilerplate
    """
    filtered = []
    for c in candidates:
        text = c["document"].strip()
        if len(text) < 50:
            continue
        # Reject if >60% of content is non-alphabetic (likely garbled)
        alpha = sum(ch.isalpha() for ch in text)
        if alpha / max(len(text), 1) < 0.4:
            continue
        filtered.append(c)
    return filtered


def _lightweight_rerank(query: str, candidates: List[Dict], top_k: int) -> List[Dict]:
    """
    Score-based reranking using keyword density + combined RRF score.
    Cross-encoder reranking can be swapped in here when resources allow.
    """
    query_terms = set(re.findall(r"\w+", query.lower()))
    for c in candidates:
        doc_terms = re.findall(r"\w+", c["document"].lower())
        if not doc_terms:
            c["rerank_score"] = 0.0
            continue
        hit_ratio = sum(1 for t in doc_terms if t in query_terms) / len(doc_terms)
        # Boost by RRF score so retrieval rank still matters
        c["rerank_score"] = hit_ratio * 0.4 + c["combined_score"] * 0.6

    reranked = sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)
    return reranked[:top_k]


class HybridRetrievalService:
    """
    Orchestrates BM25 + vector hybrid retrieval with RRF fusion, quality
    filtering, deduplication, and reranking.
    """

    def retrieve(
        self,
        query: str,
        top_k: int = 8,
        bm25_top_k: int = 15,
        vector_top_k: int = 15,
        bm25_weight: float = 0.4,
        vector_weight: float = 0.6,
    ) -> Tuple[List[Dict], Dict]:
        """
        Returns:
            results: List of chunk dicts with scores
            metrics: Dict with retrieval diagnostics
        """
        # ── Step 1: BM25 retrieval ────────────────────────────────────────────
        bm25_results = bm25_service.search(query, top_k=bm25_top_k)
        logger.info(f"[Hybrid] BM25 returned {len(bm25_results)} results")

        # ── Step 2: Vector retrieval ──────────────────────────────────────────
        query_embedding = embedding_service.generate_embedding(query)
        vector_raw = vector_store.search(query_embedding, top_k=vector_top_k)

        vector_docs = vector_raw.get("documents", [[]])[0]
        vector_metas = vector_raw.get("metadatas", [[]])[0]
        vector_distances = vector_raw.get("distances", [[]])[0]
        # Convert cosine distance to similarity (ChromaDB uses cosine distance: 0=identical)
        vector_scores = [max(0.0, 1.0 - d) for d in vector_distances]

        logger.info(f"[Hybrid] Vector search returned {len(vector_docs)} results")

        # ── Step 3: RRF Fusion ────────────────────────────────────────────────
        # Build doc_id → candidate map using document text as key
        fusion: Dict[str, Dict] = {}

        for rank, item in enumerate(bm25_results, start=1):
            key = item["document"][:120]  # use snippet as key
            if key not in fusion:
                fusion[key] = {
                    "document": item["document"],
                    "metadata": item["metadata"],
                    "bm25_score": item["bm25_score"],
                    "vector_score": 0.0,
                    "bm25_rrf": 0.0,
                    "vector_rrf": 0.0,
                }
            fusion[key]["bm25_rrf"] = _rrf_score(rank)

        for rank, (doc, meta, vscore) in enumerate(
            zip(vector_docs, vector_metas, vector_scores), start=1
        ):
            key = doc[:120]
            if key not in fusion:
                fusion[key] = {
                    "document": doc,
                    "metadata": meta,
                    "bm25_score": 0.0,
                    "vector_score": vscore,
                    "bm25_rrf": 0.0,
                    "vector_rrf": 0.0,
                }
            else:
                fusion[key]["vector_score"] = vscore
            fusion[key]["vector_rrf"] = _rrf_score(rank)

        # Weighted RRF combined score
        for key, item in fusion.items():
            item["combined_score"] = (
                bm25_weight * item["bm25_rrf"]
                + vector_weight * item["vector_rrf"]
            )

        candidates = sorted(
            fusion.values(), key=lambda x: x["combined_score"], reverse=True
        )

        # ── Step 4: Quality filter ────────────────────────────────────────────
        candidates = _quality_filter(candidates)

        # ── Step 5: Deduplication ─────────────────────────────────────────────
        before_dedup = len(candidates)
        candidates = _deduplicate(candidates)
        after_dedup = len(candidates)
        logger.info(
            f"[Hybrid] After dedup: {after_dedup}/{before_dedup} candidates remain"
        )

        # ── Step 6: Lightweight Reranking ─────────────────────────────────────
        reranked = _lightweight_rerank(query, candidates, top_k)

        metrics = {
            "bm25_results": len(bm25_results),
            "vector_results": len(vector_docs),
            "after_fusion": len(fusion),
            "after_quality_filter": len(candidates),
            "after_dedup": after_dedup,
            "returned": len(reranked),
            "top_combined_score": reranked[0]["combined_score"] if reranked else 0.0,
            "top_bm25_score": reranked[0]["bm25_score"] if reranked else 0.0,
            "top_vector_score": reranked[0]["vector_score"] if reranked else 0.0,
        }
        logger.info(f"[Hybrid] Metrics: {metrics}")

        return reranked, metrics


hybrid_retrieval_service = HybridRetrievalService()
