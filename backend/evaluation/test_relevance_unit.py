"""Unit tests for corpus-level retrieval relevance judgements."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evaluation.relevance import is_relevant, relevant_document_ids


def test_requires_more_than_one_generic_keyword_match():
    keywords = ["Section 420", "IPC", "cheating", "property"]
    assert not is_relevant("Section 302 IPC concerns murder.", keywords)
    assert is_relevant("Section 420 IPC concerns cheating and property.", keywords)


def test_returns_stable_unique_ids_for_relevant_corpus_documents():
    documents = [
        "Article 21 protects right to life and personal liberty.",
        "Article 14 protects equality before law.",
    ]
    ids = relevant_document_ids(
        documents,
        ["Article 21", "right to life", "personal liberty"],
    )
    assert len(ids) == 1
    assert len(ids[0]) == 64


if __name__ == "__main__":
    test_requires_more_than_one_generic_keyword_match()
    test_returns_stable_unique_ids_for_relevant_corpus_documents()
    print("Corpus relevance tests passed")
