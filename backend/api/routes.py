from fastapi import APIRouter, HTTPException, Depends
from models.schemas import *
from services.rag_service import rag_service
from services.document_export import export_to_docx, export_to_pdf
from services.auth import verify_token
from fastapi.responses import FileResponse
import os

router = APIRouter()


@router.post("/legal-query", response_model=LegalResponse)
async def legal_query(request: LegalQuery, user=Depends(verify_token)):
    try:
        result = rag_service.legal_query(request.query)
        return LegalResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/case-brief", response_model=LegalResponse)
async def case_brief(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        result = rag_service.generate_case_brief(request.case_name)
        return LegalResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare-cases", response_model=LegalResponse)
async def compare_cases(request: CompareCasesRequest, user=Depends(verify_token)):
    try:
        result = rag_service.compare_cases(request.case1, request.case2)
        return LegalResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat", response_model=LegalResponse)
async def chat(request: ChatRequest, user=Depends(verify_token)):
    try:
        result = rag_service.chatbot_response(
            request.message,
            request.conversation_history
        )
        return LegalResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/docx")
async def export_docx(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        result = rag_service.generate_case_brief(request.case_name)
        filename = export_to_docx(result['answer'], request.case_name)
        return FileResponse(filename, filename=f"{request.case_name}.docx")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    return {"status": "healthy"}
