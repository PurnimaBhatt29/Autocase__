"""Focused tests for language normalization and evidence-preserving output."""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.language_service import LanguageService


def test_prepare_query_uses_detected_language_and_english_retrieval_query():
    service = LanguageService()
    with patch(
        "services.language_service.llm_service.generate_response",
        return_value='{"language_code":"hi","retrieval_query":"Explain the Maneka Gandhi case"}',
    ):
        result = service.prepare_query("मनेका गांधी केस समझाइए")

    assert result["language_code"] == "hi"
    assert result["language_name"] == "Hindi"
    assert result["retrieval_query"] == "Explain the Maneka Gandhi case"


def test_localized_answer_is_rejected_when_a_source_citation_is_lost():
    service = LanguageService()
    original = "The Court relied on Article 21. [Source 1]"
    with patch(
        "services.language_service.llm_service.generate_response",
        return_value="न्यायालय ने अनुच्छेद 21 पर भरोसा किया।",
    ):
        translated, translated_ok = service.localize_answer(original, "hi")

    assert translated == original
    assert translated_ok is False


def test_voice_transcription_uses_provider_language_when_available():
    service = LanguageService()
    with patch(
        "services.language_service.llm_service.transcribe_audio",
        return_value={"text": "केशवानंद भारती केस", "language": "hi"},
    ):
        result = service.transcribe(b"audio", "query.webm", "audio/webm")

    assert result == {
        "transcript": "केशवानंद भारती केस",
        "language_code": "hi",
        "language_name": "Hindi",
    }


if __name__ == "__main__":
    test_prepare_query_uses_detected_language_and_english_retrieval_query()
    test_localized_answer_is_rejected_when_a_source_citation_is_lost()
    test_voice_transcription_uses_provider_language_when_available()
    print("Language service tests passed")
