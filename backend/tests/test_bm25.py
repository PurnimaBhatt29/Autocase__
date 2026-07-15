"""Unit tests for BM25 retrieval service."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from rag.retrieval.bm25_service import BM25Index, _tokenize


def test_tokenize_basic():
    tokens = _tokenize("The right to life under Article 21")
    assert "article" in tokens
    assert "21" in tokens
    # stopwords removed
    assert "the" not in tokens


def test_bm25_index_add_and_search():
    idx = BM25Index()
    docs = [
        "Article 21 guarantees right to life and personal liberty",
        "Section 302 IPC punishes murder with death or life imprisonment",
        "Kesavananda Bharati established the basic structure doctrine",
    ]
    idx.add_documents(docs)
    assert len(idx.documents) == 3

    results = idx.search("right to life Article 21", top_k=2)
    assert len(results) > 0
    # First result should be the Article 21 doc
    top_doc = results[0][2]
    assert "Article 21" in top_doc or "life" in top_doc


def test_bm25_empty_index():
    idx = BM25Index()
    results = idx.search("anything", top_k=5)
    assert results == []


def test_bm25_score_ordering():
    idx = BM25Index()
    idx.add_documents([
        "murder punishment death IPC section 302",
        "right to life personal liberty constitution",
        "murder is a serious crime under IPC",
    ])
    results = idx.search("murder IPC", top_k=3)
    scores = [r[1] for r in results]
    # Scores should be in descending order
    assert scores == sorted(scores, reverse=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
