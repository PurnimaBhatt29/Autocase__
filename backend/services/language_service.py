"""Language normalization around AutoCase's source-grounded legal workflow."""

import json
import logging
import re
from typing import Dict, Iterable, Optional, Tuple

from services.llm_service import llm_service


logger = logging.getLogger(__name__)


class LanguageService:
    """Detect language and translate presentation text without changing legal sources."""

    _LANGUAGES = {
        "en": "English",
        "hi": "Hindi",
        "bn": "Bengali",
        "gu": "Gujarati",
        "kn": "Kannada",
        "ml": "Malayalam",
        "mr": "Marathi",
        "or": "Odia",
        "pa": "Punjabi",
        "ta": "Tamil",
        "te": "Telugu",
        "ur": "Urdu",
        "as": "Assamese",
        "ne": "Nepali",
        "sa": "Sanskrit",
        "ar": "Arabic",
        "de": "German",
        "es": "Spanish",
        "fr": "French",
        "id": "Indonesian",
        "ja": "Japanese",
        "ko": "Korean",
        "pt": "Portuguese",
        "ru": "Russian",
        "zh": "Chinese",
    }
    _SCRIPT_HINTS = (
        ("bn", r"[\u0980-\u09FF]"),
        ("gu", r"[\u0A80-\u0AFF]"),
        ("kn", r"[\u0C80-\u0CFF]"),
        ("ml", r"[\u0D00-\u0D7F]"),
        ("hi", r"[\u0900-\u097F]"),
        ("or", r"[\u0B00-\u0B7F]"),
        ("pa", r"[\u0A00-\u0A7F]"),
        ("ta", r"[\u0B80-\u0BFF]"),
        ("te", r"[\u0C00-\u0C7F]"),
        ("ur", r"[\u0600-\u06FF]"),
    )
    _MAX_QUERY_CHARS = 2_000

    @classmethod
    def _language_name(cls, code: Optional[str]) -> str:
        return cls._LANGUAGES.get((code or "").lower(), "English")

    @classmethod
    def _normalise_language_code(cls, code: Optional[str]) -> str:
        code = (code or "").lower().strip()
        return code if code in cls._LANGUAGES else ""

    @classmethod
    def _script_language_hint(cls, text: str) -> str:
        for code, pattern in cls._SCRIPT_HINTS:
            if re.search(pattern, text or ""):
                return code
        return "en"

    @staticmethod
    def _parse_json_object(value: str) -> Optional[Dict]:
        if not value or value.startswith("Error:") or value.startswith("Error generating response:"):
            return None
        match = re.search(r"\{.*\}", value, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None

    def prepare_query(self, query: str, language_hint: Optional[str] = None) -> Dict:
        """Detect a typed or transcribed language and make an English retrieval query.

        The original input is returned for display.  Only the separate
        ``retrieval_query`` is translated, so the RAG source-verification path
        continues to operate on a consistent language.
        """
        original_query = (query or "").strip()
        if not original_query:
            return {
                "original_query": "",
                "retrieval_query": "",
                "language_code": "en",
                "language_name": "English",
                "translated_for_retrieval": False,
            }

        hint = self._normalise_language_code(language_hint)
        fallback_code = hint or self._script_language_hint(original_query)
        prompt = f"""Identify the language of this Indian legal research query and translate it to English for legal-source retrieval.

Return JSON only with exactly these fields:
{{"language_code":"ISO-639-1 code", "retrieval_query":"English query"}}

Rules:
- Do not answer the query.
- Detect Hinglish and other mixed-language text correctly.
- Preserve case names, court names, citations, Article numbers, Section numbers, statute abbreviations, and years exactly when they are already in English.
- If a case name is written in an Indian script, use its established English legal spelling only when confident; otherwise transliterate it.
- The query must not gain facts, citations, or legal conclusions.

Audio language hint, if available: {hint or "none"}
Query: {original_query[:self._MAX_QUERY_CHARS]}"""

        try:
            response = llm_service.generate_response(
                prompt,
                system_message="You are a deterministic language-identification and translation service.",
                max_tokens=400,
            )
            parsed = self._parse_json_object(response)
            code = self._normalise_language_code((parsed or {}).get("language_code")) or fallback_code
            retrieval_query = ((parsed or {}).get("retrieval_query") or original_query).strip()
            if not retrieval_query or len(retrieval_query) > self._MAX_QUERY_CHARS:
                retrieval_query = original_query
        except Exception as exc:  # Never block an existing legal search over translation.
            logger.warning("Language preparation failed; using original query: %s", exc)
            code = fallback_code
            retrieval_query = original_query

        return {
            "original_query": original_query,
            "retrieval_query": retrieval_query,
            "language_code": code,
            "language_name": self._language_name(code),
            "translated_for_retrieval": retrieval_query != original_query,
        }

    @staticmethod
    def _protected_tokens(answer: str) -> Iterable[str]:
        patterns = (
            r"https?://[^\s)\]>]+",
            r"\[(?:Case\s+\d+\s+)?Source\s+\d+\]",
            r"\b(?:Article|Section)\s+\d+[A-Za-z()\-]*",
        )
        tokens = set()
        for pattern in patterns:
            tokens.update(re.findall(pattern, answer or "", re.IGNORECASE))
        return tokens

    def localize_answer(self, answer: str, language_code: Optional[str]) -> Tuple[str, bool]:
        """Translate explanation prose while rejecting translations that lose citations."""
        code = self._normalise_language_code(language_code)
        if not answer or not code or code == "en":
            return answer, False

        prompt = f"""Translate the explanatory prose in this Indian legal-research answer into {self._language_name(code)}.

Return Markdown only. Do not add, remove, reinterpret, or invent legal facts. Preserve exactly:
- every URL;
- every bracketed source citation such as [Source 1] and [Case 2 Source 1];
- case names, court names, citations, dates, Article and Section references;
- Markdown tables, headings, and quoted judgment text.

Answer to translate:
{answer}"""
        translated = llm_service.generate_response(
            prompt,
            system_message="You are a precise legal translation service. Preserve all legal identifiers verbatim.",
            max_tokens=2400,
        )
        if not translated or translated.startswith("Error:") or translated.startswith("Error generating response:"):
            return answer, False

        protected_tokens = self._protected_tokens(answer)
        if any(token not in translated for token in protected_tokens):
            logger.warning("Rejected localized answer because a protected legal token was lost")
            return answer, False
        return translated, True

    def transcribe(self, audio_bytes: bytes, filename: str, content_type: str = None) -> Dict:
        """Transcribe audio and return detected language plus the editable transcript."""
        payload = llm_service.transcribe_audio(audio_bytes, filename, content_type)
        transcript = (payload.get("text") or "").strip()
        code = self._normalise_language_code(payload.get("language")) or self._script_language_hint(transcript)
        if not transcript:
            raise ValueError("No speech was detected in the recording.")
        return {
            "transcript": transcript,
            "language_code": code,
            "language_name": self._language_name(code),
        }


language_service = LanguageService()
