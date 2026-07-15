"""Unit tests for hybrid retrieval utilities."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from rag.retrieval.hybrid_retrieval import (
    _rrf_score, _deduplicate, _quality_filter, _lightweight_rerank
)


def test_rrf_score_decreases_with_rank():
    s1 = _rrf_score(1)
    s10 = _rrf_score(10)
    s100 = _rrf_score(100)
    assert s1 > s10 > s100


def test_quality_filter_removes_short():
    candidates = [
        {"document": "short", "combined_score": 1.0},
        {"document": "This is a long enough document with plenty of legal content about Article 21.", "combined_score": 0.8},
    ]
    filtered = _quality_filter(candidates)
    assert len(filtered) == 1
    assert "Article 21" in filtered[0]["document"]


def test_deduplicate_removes_near_dups():
    doc = "Article 21 guarantees the right to life and personal liberty in India under the constitution"
    candidates = [
        {"document": doc, "combined_score": 1.0},
        {"document": doc + " and more text", "combined_score": 0.9},  # very similar
        {"document": "Section 302 IPC murder punishment death", "combined_score": 0.5},
    ]
    unique = _deduplicate(candidates)
    # Should have removed one of the near-duplicates
    assert len(unique) <= 2


def test_rerank_returns_top_k():
    candidates = [
        {"document": "Article 21 right to life personal liberty", "combined_score": 0.5},
        {"document": "Section 302 murder IPC punishment", "combined_score": 0.4},
        {"document": "Kesavananda Bharati basic structure doctrine", "combined_score": 0.3},
    ]
    for c in candidates:
        c["bm25_score"] = 0.0
        c["vector_score"] = 0.0
    reranked = _lightweight_rerank("Article 21", candidates, top_k=2)
    assert len(reranked) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
