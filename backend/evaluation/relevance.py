"""Deterministic relevance judgements used by retrieval evaluation."""

import hashlib
from typing import Iterable, List


def document_id(document: str) -> str:
    """Create a stable ID independent of Chroma's generated document ID."""
    normalized = " ".join((document or "").split()).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def is_relevant(document: str, keywords: Iterable[str]) -> bool:
    """Require two expected concepts to prevent broad-word false positives.

    A query such as a particular IPC section should not mark every document
    containing only the word ``IPC`` as relevant. The current evaluation set
    supplies multiple legal concepts for every query, so two matches give a
    more conservative and useful automated relevance judgement.
    """
    expected = [keyword.lower() for keyword in keywords if keyword]
    if not expected:
        return False
    text = (document or "").lower()
    matches = sum(1 for keyword in expected if keyword in text)
    threshold = 1 if len(expected) == 1 else 2
    return matches >= threshold


def relevant_document_ids(documents: Iterable[str], keywords: Iterable[str]) -> List[str]:
    """Return IDs for every corpus document that satisfies the relevance rule."""
    return [
        document_id(document)
        for document in documents
        if is_relevant(document, keywords)
    ]
