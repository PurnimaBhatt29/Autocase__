"""Regression tests for audience-specific, source-safe answer modes.

Run from backend with:
    python -m evaluation.test_answer_mode_unit
"""

import os
import sys
import types
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.modules.setdefault(
    "rag.embeddings.embedding_service", types.SimpleNamespace(embedding_service=object())
)
sys.modules.setdefault(
    "rag.retrieval.vector_store", types.SimpleNamespace(vector_store=object())
)

from models.schemas import CaseBriefRequest, ChatRequest, CompareCasesRequest, LegalQuery
from services.answer_mode import answer_mode_guidance, normalise_answer_mode
from services.rag_service import RAGService


def test_requests_default_to_student_and_only_allow_supported_modes():
    assert LegalQuery(query="Article 21").answer_mode == "student"
    assert CaseBriefRequest(case_name="Example", answer_mode="advocate").answer_mode == "advocate"
    assert CompareCasesRequest(case1="A", case2="B", answer_mode="client").answer_mode == "client"
    assert ChatRequest(message="Explain Article 14").answer_mode == "student"


def test_modes_keep_the_source_safety_rules_and_change_audience_guidance():
    for mode, audience in (
        ("student", "Audience: law student."),
        ("advocate", "Audience: advocate."),
        ("client", "Audience: client or non-lawyer."),
    ):
        guidance = answer_mode_guidance(mode)
        assert audience in guidance
        assert "changes only explanation style" in guidance
        assert "source-citation" in guidance
        assert "legal advice" in guidance
    assert normalise_answer_mode("unknown") == "student"


def test_case_brief_keeps_existing_citation_requirement_in_each_mode():
    service = RAGService()
    source = {"case_name": "Example v State", "url": "https://indiankanoon.org/doc/1/"}
    with patch.object(service, "retrieve_verified_case_context", return_value=("Verified excerpt", [source])):
        with patch("services.rag_service.llm_service.generate_response", return_value="Verified answer [Source 1]") as generate:
            result = service.generate_case_brief("Example v State", "client")

    prompt = generate.call_args.args[0]
    assert "Every factual statement" in prompt
    assert "Audience: client or non-lawyer." in prompt
    assert result["metadata"]["answer_mode"] == "client"
    assert result["sources"] == [source]


if __name__ == "__main__":
    test_requests_default_to_student_and_only_allow_supported_modes()
    test_modes_keep_the_source_safety_rules_and_change_audience_guidance()
    test_case_brief_keeps_existing_citation_requirement_in_each_mode()
    print("Answer mode tests passed")
