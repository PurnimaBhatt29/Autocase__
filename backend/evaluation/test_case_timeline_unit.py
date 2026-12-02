"""Regression tests for source-grounded case timelines.

Run from backend with:
    python -m evaluation.test_case_timeline_unit
"""

import os
import sys
import types
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Timeline extraction does not need Chroma or an embedding model. Stub their
# lazy services so this focused regression test remains fast and offline.
sys.modules.setdefault(
    "rag.embeddings.embedding_service", types.SimpleNamespace(embedding_service=object())
)
sys.modules.setdefault(
    "rag.retrieval.vector_store", types.SimpleNamespace(vector_store=object())
)

from services.rag_service import RAGService


VERIFIED_CASE = {
    "case_name": "Example Appellant vs Example State on 26 September, 2018",
    "url": "https://indiankanoon.org/doc/123456/",
    "source": "Indian Kanoon",
    "court": "Supreme Court of India",
    "decision_date": "26 September, 2018",
    "judgement": """
        The present appeal is against the judgment and order dated 24 August 2017
        of the High Court of Delhi, by which the writ petition was dismissed.

        In an unrelated precedent, the Supreme Court considered a High Court order
        dated 10 January 2010 in a different appeal.

        The present appeal is allowed and the impugned order dated 24 August 2017
        is set aside.
    """,
}


def test_timeline_lists_only_current_source_and_explicit_procedural_history():
    service = RAGService()
    with patch.object(
        service, "_resolve_title_verified_case", return_value={"status": "verified", "case": VERIFIED_CASE}
    ):
        timeline = service.generate_case_timeline(
            "Example Appellant v Example State", VERIFIED_CASE["url"]
        )

    assert len(timeline["sources"]) == 1
    assert timeline["sources"][0]["url"] == VERIFIED_CASE["url"]
    assert timeline["events"][-1]["stage"] == "Verified judgment"
    history = [event for event in timeline["events"] if event["stage"] == "Procedural history"]
    assert len(history) == 1
    assert history[0]["date"] == "24 August 2017"
    assert history[0]["court"] == "High Court of Delhi"
    assert history[0]["source_url"] == VERIFIED_CASE["url"]
    assert all("10 January 2010" not in event["description"] for event in timeline["events"])


def test_timeline_surfaces_absent_lower_court_source_instead_of_inventing_one():
    service = RAGService()
    judgment_without_history = {**VERIFIED_CASE, "judgement": "The appeal is disposed of."}
    with patch.object(
        service, "_resolve_title_verified_case", return_value={"status": "verified", "case": judgment_without_history}
    ):
        timeline = service.generate_case_timeline("Example Appellant v Example State")

    assert len(timeline["events"]) == 1
    assert timeline["events"][0]["stage"] == "Verified judgment"
    assert timeline["unavailable_stages"]
    assert "no dated lower-court procedural history" in timeline["unavailable_stages"][0]["message"].lower()


def test_timeline_refuses_an_unverified_case():
    service = RAGService()
    with patch.object(service, "_resolve_title_verified_case", return_value={"status": "not_found", "candidates": []}):
        timeline = service.generate_case_timeline("Unknown v State")

    assert timeline["events"] == []
    assert "verified judgment source" in timeline["message"]


if __name__ == "__main__":
    test_timeline_lists_only_current_source_and_explicit_procedural_history()
    test_timeline_surfaces_absent_lower_court_source_instead_of_inventing_one()
    test_timeline_refuses_an_unverified_case()
    print("Case timeline tests passed")
