from pydantic import BaseModel
from typing import Optional, List


# ── Existing schemas (unchanged) ──────────────────────────────────────────────

class LegalQuery(BaseModel):
    query: str
    top_k: Optional[int] = 5


class CaseBriefRequest(BaseModel):
    case_name: str


class CompareCasesRequest(BaseModel):
    case1: str
    case2: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[dict]] = []
    session_id: Optional[str] = None   # NEW: optional session persistence
    doc_id: Optional[str] = None       # NEW: optional linked PDF


class LegalResponse(BaseModel):
    answer: str
    sources: List[dict]
    metadata: Optional[dict] = None


# ── Feature 2: Chat history schemas ───────────────────────────────────────────

class CreateSessionRequest(BaseModel):
    user_id: str
    title: Optional[str] = "New Chat"


class RenameSessionRequest(BaseModel):
    title: str


class SaveMessageRequest(BaseModel):
    session_id: str
    role: str
    content: str
    doc_id: Optional[str] = None


# ── Feature 1: PDF upload response ────────────────────────────────────────────

class PDFUploadResponse(BaseModel):
    doc_id: str
    filename: str
    pages_extracted: int
    chunks_stored: int
    upload_time: str
    message: str


class PDFDeleteResponse(BaseModel):
    doc_id: str
    chunks_deleted: int
    file_deleted: bool
    message: str


class PDFListItem(BaseModel):
    doc_id: str
    filename: str
    upload_time: str
