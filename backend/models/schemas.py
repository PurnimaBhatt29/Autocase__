from pydantic import BaseModel
from typing import Optional, List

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

class LegalResponse(BaseModel):
    answer: str
    sources: List[dict]
    metadata: Optional[dict] = None
