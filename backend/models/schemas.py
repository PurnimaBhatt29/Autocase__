from pydantic import BaseModel, Field
from typing import Optional, List, Literal

AnswerMode = Literal["student", "advocate", "client"]

class LegalQuery(BaseModel):
    query: str
    top_k: Optional[int] = 5
    language_code: Optional[str] = None
    answer_mode: AnswerMode = "student"
    # Provided only after the user selects a title-verified Indian Kanoon result.
    source_url: Optional[str] = None

class CaseBriefRequest(BaseModel):
    case_name: str
    language_code: Optional[str] = None
    answer_mode: AnswerMode = "student"

class CompareCasesRequest(BaseModel):
    case1: str
    case2: str
    # Set only after the user chooses a title-verified Indian Kanoon judgment
    # from an ambiguity prompt. Optional fields preserve existing API clients.
    case1_source_url: Optional[str] = None
    case2_source_url: Optional[str] = None
    case1_language_code: Optional[str] = None
    case2_language_code: Optional[str] = None
    answer_mode: AnswerMode = "student"

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[dict]] = []
    language_code: Optional[str] = None
    answer_mode: AnswerMode = "student"

class LegalResponse(BaseModel):
    answer: str
    sources: List[dict]
    metadata: Optional[dict] = None


class CaseTimelineRequest(BaseModel):
    case_name: str
    source_url: Optional[str] = None


class CaseTimelineEvent(BaseModel):
    event_id: str
    date: str
    court: str
    stage: str
    event_type: str
    outcome: str
    description: str
    source_url: str
    source_title: str
    source_location: str
    source_excerpt: str
    reference_type: str
    verified: bool


class CaseTimelineUnavailableStage(BaseModel):
    stage: str
    message: str


class CaseTimelineResponse(BaseModel):
    case_name: str
    source_title: str
    events: List[CaseTimelineEvent] = Field(default_factory=list)
    unavailable_stages: List[CaseTimelineUnavailableStage] = Field(default_factory=list)
    sources: List[dict] = Field(default_factory=list)
    message: str = ""
    metadata: dict = Field(default_factory=dict)

class VoiceTranscriptionResponse(BaseModel):
    transcript: str
    language_code: str
    language_name: str


class UploadedDocumentResponse(BaseModel):
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    location_count: int
    segment_count: int


class DocumentQuestionRequest(BaseModel):
    question: str


class DocumentSource(BaseModel):
    location: str
    excerpt: str


class DocumentAnalysisResponse(BaseModel):
    answer: str
    document: UploadedDocumentResponse
    sources: List[DocumentSource]


class ResearchFolderCreate(BaseModel):
    name: str


class ResearchFolderUpdate(BaseModel):
    name: str


class ResearchFolderResponse(BaseModel):
    folder_id: str
    name: str
    created_at: str
    item_count: int = 0


class ResearchItemCreate(BaseModel):
    title: str
    content: str
    item_type: str = "research"
    sources: List[dict] = Field(default_factory=list)
    folder_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    note: str = ""
    bookmarked: bool = True


class ResearchItemUpdate(BaseModel):
    title: Optional[str] = None
    folder_id: Optional[str] = None
    tags: Optional[List[str]] = None
    note: Optional[str] = None
    bookmarked: Optional[bool] = None


class ResearchItemResponse(BaseModel):
    item_id: str
    title: str
    content: str
    item_type: str
    sources: List[dict] = Field(default_factory=list)
    folder_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    note: str = ""
    bookmarked: bool
    created_at: str
    updated_at: str
