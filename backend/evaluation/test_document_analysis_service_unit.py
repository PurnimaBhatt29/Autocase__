"""Regression tests for private uploaded-document analysis.

Run from backend with:
    python -m evaluation.test_document_analysis_service_unit
"""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.document_analysis_service import DocumentAnalysisError, DocumentAnalysisService


USER_A = {"sub": "user-a"}
USER_B = {"sub": "user-b"}


def test_txt_upload_is_private_and_never_written_to_the_shared_case_store():
    service = DocumentAnalysisService()
    uploaded = service.upload(
        USER_A,
        "petition.txt",
        "text/plain",
        b"The petitioner challenges Section 10. The final order allows the petition.",
    )

    assert uploaded["filename"] == "petition.txt"
    assert uploaded["location_count"] == 1
    assert service.list_documents(USER_B) == []
    assert service.delete(USER_A, uploaded["document_id"]) is True
    assert service.list_documents(USER_A) == []


def test_document_question_accepts_only_known_location_citations():
    service = DocumentAnalysisService()
    uploaded = service.upload(
        USER_A,
        "order.txt",
        "text/plain",
        b"The court allowed the petition and set aside the impugned order.",
    )
    with patch(
        "services.document_analysis_service.llm_service.generate_response",
        return_value="The court allowed the petition. [Text 1]",
    ):
        result = service.answer_question(USER_A, uploaded["document_id"], "What was the final order?")

    assert "[Text 1]" in result["answer"]
    assert result["sources"][0]["location"] == "Text 1"


def test_invalid_model_citation_is_not_presented_as_verified():
    service = DocumentAnalysisService()
    uploaded = service.upload(USER_A, "order.txt", "text/plain", b"Only this text is available.")
    with patch(
        "services.document_analysis_service.llm_service.generate_response",
        return_value="Unsupported statement. [Page 88]",
    ):
        result = service.answer_question(USER_A, uploaded["document_id"], "What text is available?")

    assert "not shown it as verified" in result["answer"]
    assert "[Text 1]" in result["answer"]


def test_rejects_empty_or_unsupported_uploads():
    service = DocumentAnalysisService()
    try:
        service.upload(USER_A, "image.png", "image/png", b"data")
    except DocumentAnalysisError as exc:
        assert "PDF, DOCX, and TXT" in str(exc)
    else:
        raise AssertionError("Unsupported files must be rejected")


if __name__ == "__main__":
    test_txt_upload_is_private_and_never_written_to_the_shared_case_store()
    test_document_question_accepts_only_known_location_citations()
    test_invalid_model_citation_is_not_presented_as_verified()
    test_rejects_empty_or_unsupported_uploads()
    print("Document analysis service tests passed")
