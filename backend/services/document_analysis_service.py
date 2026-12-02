"""Private, source-grounded analysis for user-uploaded legal documents.

Uploaded bytes are parsed in memory and immediately discarded.  The extracted
text is kept only in this process, scoped by the authenticated user id; it is
never added to the shared public-case Chroma collection.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
from threading import RLock
from typing import Dict, Iterable, List, Optional, Tuple
from uuid import uuid4
import re

from docx import Document

from services.config import config
from services.llm_service import llm_service

try:  # Imported lazily so the API can still start with a clear PDF-specific error.
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - exercised in deployments without optional package
    PdfReader = None


class DocumentAnalysisError(ValueError):
    """A safe, user-facing document-analysis failure."""


@dataclass(frozen=True)
class DocumentSegment:
    location: str
    text: str


@dataclass
class UploadedDocument:
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    segments: List[DocumentSegment]

    @property
    def page_count(self) -> int:
        return len({segment.location for segment in self.segments})


class DocumentAnalysisService:
    """Small per-user in-memory workspace for private legal document analysis."""

    _ALLOWED_SUFFIXES = {".pdf", ".docx", ".txt"}
    _MAX_SEGMENT_CHARS = 1800
    _MAX_CONTEXT_SEGMENTS = 12
    _MAX_QUESTION_SEGMENTS = 7

    def __init__(self):
        self._documents: Dict[str, OrderedDict[str, UploadedDocument]] = {}
        self._lock = RLock()

    @staticmethod
    def _safe_filename(filename: Optional[str]) -> str:
        value = PurePath(filename or "uploaded-document").name.strip()
        return value or "uploaded-document"

    @classmethod
    def _suffix(cls, filename: str) -> str:
        return PurePath(filename).suffix.lower()

    @staticmethod
    def _user_key(user: Optional[Dict]) -> str:
        return str((user or {}).get("sub") or "anonymous")

    @classmethod
    def _split_segment(cls, location: str, text: str) -> List[DocumentSegment]:
        clean = re.sub(r"\s+", " ", text or "").strip()
        if not clean:
            return []
        if len(clean) <= cls._MAX_SEGMENT_CHARS:
            return [DocumentSegment(location, clean)]

        parts, current = [], ""
        for sentence in re.split(r"(?<=[.!?।])\s+", clean):
            if len(f"{current} {sentence}".strip()) > cls._MAX_SEGMENT_CHARS and current:
                parts.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
        if current:
            parts.append(current)
        return [DocumentSegment(location, part) for part in parts if part]

    @classmethod
    def _extract_pdf(cls, payload: bytes) -> List[DocumentSegment]:
        if PdfReader is None:
            raise DocumentAnalysisError(
                "PDF analysis is temporarily unavailable because the PDF parser is not installed."
            )
        try:
            reader = PdfReader(BytesIO(payload))
            if reader.is_encrypted:
                raise DocumentAnalysisError("Password-protected PDFs are not supported. Upload an unlocked copy.")
            segments: List[DocumentSegment] = []
            for page_number, page in enumerate(reader.pages, start=1):
                try:
                    page_text = page.extract_text() or ""
                except Exception as exc:
                    raise DocumentAnalysisError(
                        f"Text could not be read from PDF page {page_number}."
                    ) from exc
                segments.extend(cls._split_segment(f"Page {page_number}", page_text))
        except DocumentAnalysisError:
            raise
        except Exception as exc:
            raise DocumentAnalysisError("This PDF could not be read. Upload a valid text-based PDF.") from exc
        if not segments:
            raise DocumentAnalysisError(
                "No readable text was found. This may be a scanned PDF; upload an OCR-processed PDF."
            )
        return segments

    @classmethod
    def _extract_docx(cls, payload: bytes) -> List[DocumentSegment]:
        try:
            document = Document(BytesIO(payload))
        except Exception as exc:
            raise DocumentAnalysisError("This DOCX file could not be read. Upload a valid .docx file.") from exc

        segments: List[DocumentSegment] = []
        for paragraph_number, paragraph in enumerate(document.paragraphs, start=1):
            segments.extend(cls._split_segment(f"Paragraph {paragraph_number}", paragraph.text))
        for table_number, table in enumerate(document.tables, start=1):
            rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
            segments.extend(cls._split_segment(f"Table {table_number}", "\n".join(rows)))
        if not segments:
            raise DocumentAnalysisError("No readable text was found in this DOCX file.")
        return segments

    @classmethod
    def _extract_txt(cls, payload: bytes) -> List[DocumentSegment]:
        text = ""
        for encoding in ("utf-8", "utf-16", "latin-1"):
            try:
                text = payload.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if not text.strip():
            raise DocumentAnalysisError("No readable text was found in this TXT file.")
        segments: List[DocumentSegment] = []
        for block_number, block in enumerate(re.split(r"\n\s*\n", text), start=1):
            segments.extend(cls._split_segment(f"Text {block_number}", block))
        return segments

    def upload(self, user: Dict, filename: Optional[str], media_type: Optional[str], payload: bytes) -> Dict:
        safe_name = self._safe_filename(filename)
        suffix = self._suffix(safe_name)
        if suffix not in self._ALLOWED_SUFFIXES:
            raise DocumentAnalysisError("Only PDF, DOCX, and TXT files are supported.")
        if not payload:
            raise DocumentAnalysisError("The uploaded file is empty.")
        if len(payload) > config.MAX_DOCUMENT_UPLOAD_BYTES:
            raise DocumentAnalysisError("The document is too large. Keep uploads under 10 MB.")

        extractors = {".pdf": self._extract_pdf, ".docx": self._extract_docx, ".txt": self._extract_txt}
        segments = extractors[suffix](payload)
        if sum(len(segment.text) for segment in segments) > config.MAX_DOCUMENT_EXTRACTED_CHARS:
            raise DocumentAnalysisError("The extracted document text is too large to analyze safely.")

        user_key = self._user_key(user)
        stored = UploadedDocument(
            document_id=str(uuid4()),
            filename=safe_name,
            media_type=media_type or "application/octet-stream",
            size_bytes=len(payload),
            segments=segments,
        )
        with self._lock:
            workspace = self._documents.setdefault(user_key, OrderedDict())
            if len(workspace) >= config.MAX_UPLOADED_DOCUMENTS_PER_USER:
                workspace.popitem(last=False)
            workspace[stored.document_id] = stored
        return self._metadata(stored)

    def list_documents(self, user: Dict) -> List[Dict]:
        with self._lock:
            return [self._metadata(document) for document in self._documents.get(self._user_key(user), {}).values()]

    def delete(self, user: Dict, document_id: str) -> bool:
        with self._lock:
            return self._documents.get(self._user_key(user), {}).pop(document_id, None) is not None

    def _document(self, user: Dict, document_id: str) -> UploadedDocument:
        with self._lock:
            document = self._documents.get(self._user_key(user), {}).get(document_id)
        if not document:
            raise DocumentAnalysisError("This upload was not found in your private workspace. Upload it again to continue.")
        return document

    @staticmethod
    def _metadata(document: UploadedDocument) -> Dict:
        return {
            "document_id": document.document_id,
            "filename": document.filename,
            "media_type": document.media_type,
            "size_bytes": document.size_bytes,
            "location_count": document.page_count,
            "segment_count": len(document.segments),
        }

    @staticmethod
    def _tokens(value: str) -> List[str]:
        return [token for token in re.findall(r"[a-z0-9]{3,}", (value or "").lower())]

    def _rank_segments(self, document: UploadedDocument, query: str, maximum: int) -> List[DocumentSegment]:
        query_tokens = set(self._tokens(query))
        if not query_tokens:
            return document.segments[:maximum]
        ranked = []
        for index, segment in enumerate(document.segments):
            text = segment.text.lower()
            score = sum(text.count(token) for token in query_tokens)
            if score:
                ranked.append((score, -index, segment))
        if not ranked:
            return []
        return [item[2] for item in sorted(ranked, reverse=True)[:maximum]]

    def _analysis_segments(self, document: UploadedDocument) -> List[DocumentSegment]:
        if len(document.segments) <= self._MAX_CONTEXT_SEGMENTS:
            return document.segments
        selected = {0, len(document.segments) - 1}
        themes = ("petitioner", "respondent", "issue", "section", "article", "held", "order", "therefore")
        for theme in themes:
            matches = [index for index, item in enumerate(document.segments) if theme in item.text.lower()]
            if matches:
                selected.add(matches[0])
        for index in range(1, len(document.segments) - 1):
            if len(selected) >= self._MAX_CONTEXT_SEGMENTS:
                break
            selected.add(index)
        return [document.segments[index] for index in sorted(selected)[:self._MAX_CONTEXT_SEGMENTS]]

    @staticmethod
    def _context(segments: Iterable[DocumentSegment]) -> str:
        return "\n\n---\n\n".join(f"[{item.location}]\n{item.text}" for item in segments)

    @staticmethod
    def _citations_are_valid(answer: str, segments: Iterable[DocumentSegment]) -> bool:
        valid = {item.location for item in segments}
        citations = re.findall(r"\[([^\]]+)\]", answer or "")
        return bool(citations) and all(citation in valid for citation in citations)

    @staticmethod
    def _citation_failure(segments: Iterable[DocumentSegment]) -> str:
        excerpts = list(segments)[:3]
        rendered = "\n".join(f"- **[{item.location}]** {item.text[:450]}" for item in excerpts)
        return (
            "The model did not produce a fully source-cited analysis, so AutoCase has not shown it as verified. "
            "Review these extracted document passages instead:\n\n" + rendered
        )

    def _generate(self, prompt: str, segments: List[DocumentSegment]) -> str:
        answer = llm_service.generate_response(prompt, max_tokens=1800)
        if answer.startswith("Error:") or answer.startswith("Error generating response:"):
            return answer
        if not self._citations_are_valid(answer, segments):
            return self._citation_failure(segments)
        return answer

    def analyze(self, user: Dict, document_id: str) -> Dict:
        document = self._document(user, document_id)
        segments = self._analysis_segments(document)
        context = self._context(segments)
        prompt = f"""You are a source-grounded legal document analyst. Analyze only the uploaded document excerpts below.

Rules:
- Do not use legal knowledge, memory, or material outside these excerpts.
- Every factual statement must end with the exact page, paragraph, table, or text label where it appears, such as [Page 2] or [Paragraph 4].
- If a requested item is absent, say it is not verified in the uploaded document.
- Do not invent parties, dates, court, legal provisions, arguments, findings, or a final order.

Uploaded file: {document.filename}

Excerpts:
{context}

Create a markdown document brief with these headings when supported:
## Key Details
## Facts / Background
## Legal Issues
## Parties' Positions
## Legal Provisions
## Reasoning and Final Order
## Important Dates
"""
        return {
            "answer": self._generate(prompt, segments),
            "document": self._metadata(document),
            "sources": self._source_cards(segments),
        }

    def answer_question(self, user: Dict, document_id: str, question: str) -> Dict:
        if not question or not question.strip():
            raise DocumentAnalysisError("Enter a question about the uploaded document.")
        document = self._document(user, document_id)
        segments = self._rank_segments(document, question, self._MAX_QUESTION_SEGMENTS)
        if not segments:
            return {
                "answer": "This question is not verified in the uploaded document. No matching passage was found.",
                "document": self._metadata(document),
                "sources": [],
            }
        context = self._context(segments)
        prompt = f"""Answer the question only from the uploaded document excerpts below.

Rules:
- Do not use outside legal knowledge or infer missing facts.
- Every factual sentence must cite its exact source label, for example [Page 3].
- If the excerpts do not support the answer, say: "Not verified in the uploaded document."

Question: {question}

Document excerpts:
{context}
"""
        return {
            "answer": self._generate(prompt, segments),
            "document": self._metadata(document),
            "sources": self._source_cards(segments),
        }

    @staticmethod
    def _source_cards(segments: Iterable[DocumentSegment]) -> List[Dict]:
        cards, seen = [], set()
        for segment in segments:
            if segment.location in seen:
                continue
            seen.add(segment.location)
            cards.append({"location": segment.location, "excerpt": segment.text[:500]})
        return cards


document_analysis_service = DocumentAnalysisService()
