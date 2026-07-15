from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from models.schemas import (
    LegalQuery, LegalResponse,
    CaseBriefRequest, CompareCasesRequest, ChatRequest,
    CreateSessionRequest, RenameSessionRequest, SaveMessageRequest,
    PDFUploadResponse, PDFDeleteResponse, PDFListItem,
)
from services.rag_service import rag_service
from services.document_export import export_to_docx, export_to_pdf
from services.auth import verify_token
from typing import List
import logging
import os

logger = logging.getLogger(__name__)
router = APIRouter()


# ═══════════════════════════════════════════════════════════════════════════════
# Existing endpoints — UNCHANGED
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/legal-query", response_model=LegalResponse)
async def legal_query(request: LegalQuery, user=Depends(verify_token)):
    try:
        result = rag_service.legal_query(request.query)
        return LegalResponse(**result)
    except Exception as e:
        logger.error(f"legal_query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/case-brief", response_model=LegalResponse)
async def case_brief(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        result = rag_service.generate_case_brief(request.case_name)
        return LegalResponse(**result)
    except Exception as e:
        logger.error(f"case_brief error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare-cases", response_model=LegalResponse)
async def compare_cases(request: CompareCasesRequest, user=Depends(verify_token)):
    try:
        result = rag_service.compare_cases(request.case1, request.case2)
        return LegalResponse(**result)
    except Exception as e:
        logger.error(f"compare_cases error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat", response_model=LegalResponse)
async def chat(request: ChatRequest, user=Depends(verify_token)):
    """
    Existing chat endpoint — extended to optionally save to history.
    session_id and doc_id are optional — backward compatible.
    """
    try:
        result = rag_service.chatbot_response(
            request.message,
            request.conversation_history,
        )

        # Optional: auto-save to history if session_id provided
        if request.session_id:
            try:
                from services.history_service import history_service
                history_service.save_message(
                    session_id=request.session_id,
                    role="user",
                    content=request.message,
                    doc_id=request.doc_id,
                )
                history_service.save_message(
                    session_id=request.session_id,
                    role="assistant",
                    content=result["answer"],
                )
            except Exception as he:
                logger.warning(f"History save failed (non-fatal): {he}")

        return LegalResponse(**result)
    except Exception as e:
        logger.error(f"chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/docx")
async def export_docx(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        result = rag_service.generate_case_brief(request.case_name)
        filename = export_to_docx(result['answer'], request.case_name)
        return FileResponse(filename, filename=f"{request.case_name}.docx")
    except Exception as e:
        logger.error(f"export_docx error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    return {"status": "healthy"}


# ═══════════════════════════════════════════════════════════════════════════════
# Feature 1 — PDF Upload & Analysis
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/pdf/upload", response_model=PDFUploadResponse)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user=Depends(verify_token),
):
    """
    Upload a PDF, extract text, chunk it, embed, and store in ChromaDB.
    Processing happens synchronously so the user can query immediately after.
    """
    from services.pdf_service import pdf_service

    # Read file content
    content = await file.read()

    # Validate
    is_valid, error_msg = pdf_service.validate_file(file.filename or "upload.pdf", content)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Save to disk
    try:
        doc_id, file_path = pdf_service.save_file(file.filename or "upload.pdf", content)
    except Exception as e:
        logger.error(f"PDF save error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # Ingest synchronously (extract → embed → store)
    try:
        result = pdf_service.ingest_pdf(doc_id, file.filename or "upload.pdf", file_path)
    except ValueError as e:
        # No text extracted — clean up file
        try:
            os.remove(file_path)
        except Exception:
            pass
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"PDF ingest error: {e}")
        raise HTTPException(status_code=500, detail=f"PDF processing failed: {e}")

    return PDFUploadResponse(
        **result,
        message=f"✓ Uploaded and indexed {result['chunks_stored']} chunks from {result['pages_extracted']} pages.",
    )


@router.delete("/pdf/{doc_id}", response_model=PDFDeleteResponse)
async def delete_pdf(doc_id: str, user=Depends(verify_token)):
    """Remove all vectors and the file for a given doc_id."""
    from services.pdf_service import pdf_service
    result = pdf_service.delete_pdf(doc_id)
    return PDFDeleteResponse(
        **result,
        message=f"Deleted {result['chunks_deleted']} chunks. File removed: {result['file_deleted']}",
    )


@router.get("/pdf/list", response_model=List[PDFListItem])
async def list_pdfs(user=Depends(verify_token)):
    """List all uploaded PDFs (scanned from ChromaDB metadata)."""
    from services.pdf_service import pdf_service
    return pdf_service.list_pdfs()


# ═══════════════════════════════════════════════════════════════════════════════
# Feature 2 — Chat History (Supabase)
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/history/sessions")
async def create_session(request: CreateSessionRequest, user=Depends(verify_token)):
    """Create a new chat session."""
    from services.history_service import history_service
    session = history_service.create_session(request.user_id, request.title)
    if not session:
        raise HTTPException(status_code=500, detail="Failed to create session. Check Supabase config.")
    return session


@router.get("/history/sessions/{user_id}")
async def list_sessions(user_id: str, user=Depends(verify_token)):
    """List all sessions for a user."""
    from services.history_service import history_service
    return history_service.list_sessions(user_id)


@router.patch("/history/sessions/{session_id}")
async def rename_session(
    session_id: str,
    request: RenameSessionRequest,
    user_id: str,
    user=Depends(verify_token),
):
    """Rename a chat session."""
    from services.history_service import history_service
    ok = history_service.rename_session(session_id, user_id, request.title)
    if not ok:
        raise HTTPException(status_code=500, detail="Rename failed.")
    return {"ok": True}


@router.delete("/history/sessions/{session_id}")
async def delete_session(session_id: str, user_id: str, user=Depends(verify_token)):
    """Delete a chat session and all its messages."""
    from services.history_service import history_service
    ok = history_service.delete_session(session_id, user_id)
    if not ok:
        raise HTTPException(status_code=500, detail="Delete failed.")
    return {"ok": True}


@router.get("/history/sessions/{session_id}/messages")
async def get_messages(session_id: str, user=Depends(verify_token)):
    """Return all messages for a session."""
    from services.history_service import history_service
    return history_service.get_messages(session_id)
