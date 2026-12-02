from fastapi import APIRouter, HTTPException, Depends, File, UploadFile
from models.schemas import *
from services.rag_service import rag_service
from services.document_export import export_to_docx, export_to_pdf
from services.auth import verify_token
from services.config import config
from services.language_service import language_service
from services.document_analysis_service import document_analysis_service, DocumentAnalysisError
from services.research_workspace_service import research_workspace_service, WorkspaceError
from fastapi.responses import FileResponse
import os

router = APIRouter()


def _with_localized_answer(result: dict, language: dict) -> dict:
    """Attach language metadata without allowing translation to alter evidence."""
    answer, output_translated = language_service.localize_answer(
        result.get("answer", ""), language.get("language_code")
    )
    metadata = dict(result.get("metadata") or {})
    metadata["language"] = {
        "code": language["language_code"],
        "name": language["language_name"],
        "retrieval_query_translated": language["translated_for_retrieval"],
        "answer_translated": output_translated,
    }
    return {**result, "answer": answer, "metadata": metadata}


@router.post("/legal-query", response_model=LegalResponse)
async def legal_query(request: LegalQuery, user=Depends(verify_token)):
    try:
        language = language_service.prepare_query(request.query, request.language_code)
        result = rag_service.legal_query(
            language["retrieval_query"], request.source_url, request.answer_mode
        )
        return LegalResponse(**_with_localized_answer(result, language))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/case-brief", response_model=LegalResponse)
async def case_brief(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        language = language_service.prepare_query(request.case_name, request.language_code)
        result = rag_service.generate_case_brief(
            language["retrieval_query"], request.answer_mode
        )
        return LegalResponse(**_with_localized_answer(result, language))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/case-timeline", response_model=CaseTimelineResponse)
async def case_timeline(request: CaseTimelineRequest, user=Depends(verify_token)):
    """Return only source-supported procedural events for a verified judgment."""
    try:
        return CaseTimelineResponse(
            **rag_service.generate_case_timeline(request.case_name, request.source_url)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare-cases", response_model=LegalResponse)
async def compare_cases(request: CompareCasesRequest, user=Depends(verify_token)):
    try:
        language1 = language_service.prepare_query(
            request.case1, request.case1_language_code
        )
        language2 = language_service.prepare_query(
            request.case2, request.case2_language_code
        )
        result = rag_service.compare_cases(
            language1["retrieval_query"],
            language2["retrieval_query"],
            request.case1_source_url,
            request.case2_source_url,
            request.answer_mode,
        )
        # Prefer the first non-English query so a bilingual comparison is
        # returned in the language the user chose to lead with.
        output_language = language1
        if language1["language_code"] == "en" and language2["language_code"] != "en":
            output_language = language2
        return LegalResponse(**_with_localized_answer(result, output_language))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat", response_model=LegalResponse)
async def chat(request: ChatRequest, user=Depends(verify_token)):
    try:
        language = language_service.prepare_query(request.message, request.language_code)
        result = rag_service.chatbot_response(
            language["retrieval_query"],
            request.conversation_history,
            request.answer_mode,
        )
        return LegalResponse(**_with_localized_answer(result, language))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/docx")
async def export_docx(request: CaseBriefRequest, user=Depends(verify_token)):
    try:
        language = language_service.prepare_query(request.case_name, request.language_code)
        result = rag_service.generate_case_brief(
            language["retrieval_query"], request.answer_mode
        )
        localized = _with_localized_answer(result, language)
        filename = export_to_docx(localized['answer'], request.case_name)
        return FileResponse(filename, filename=f"{request.case_name}.docx")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transcribe", response_model=VoiceTranscriptionResponse)
async def transcribe_voice(
    audio: UploadFile = File(...), user=Depends(verify_token)
):
    """Transcribe an in-memory voice query; no audio file is retained."""
    if audio.content_type and not audio.content_type.startswith("audio/"):
        raise HTTPException(status_code=415, detail="Please upload an audio recording.")

    payload = await audio.read(config.MAX_VOICE_INPUT_BYTES + 1)
    await audio.close()
    if not payload:
        raise HTTPException(status_code=400, detail="The recording was empty.")
    if len(payload) > config.MAX_VOICE_INPUT_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too large. Please keep it under 25 MB.")

    try:
        result = language_service.transcribe(payload, audio.filename or "autocase-query.webm", audio.content_type)
        return VoiceTranscriptionResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/documents/upload", response_model=UploadedDocumentResponse)
async def upload_document(
    document: UploadFile = File(...), user=Depends(verify_token)
):
    """Parse a private legal document in memory; uploaded bytes are not stored on disk."""
    try:
        payload = await document.read(config.MAX_DOCUMENT_UPLOAD_BYTES + 1)
        result = document_analysis_service.upload(
            user, document.filename, document.content_type, payload
        )
        return UploadedDocumentResponse(**result)
    except DocumentAnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await document.close()


@router.get("/documents", response_model=list[UploadedDocumentResponse])
async def list_documents(user=Depends(verify_token)):
    return [UploadedDocumentResponse(**item) for item in document_analysis_service.list_documents(user)]


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(document_id: str, user=Depends(verify_token)):
    if not document_analysis_service.delete(user, document_id):
        raise HTTPException(status_code=404, detail="This upload was not found in your private workspace.")


@router.post("/documents/{document_id}/analyze", response_model=DocumentAnalysisResponse)
async def analyze_document(document_id: str, user=Depends(verify_token)):
    try:
        return DocumentAnalysisResponse(**document_analysis_service.analyze(user, document_id))
    except DocumentAnalysisError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/documents/{document_id}/ask", response_model=DocumentAnalysisResponse)
async def ask_document(
    document_id: str, request: DocumentQuestionRequest, user=Depends(verify_token)
):
    try:
        return DocumentAnalysisResponse(
            **document_analysis_service.answer_question(user, document_id, request.question)
        )
    except DocumentAnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/workspace/folders", response_model=list[ResearchFolderResponse])
async def list_research_folders(user=Depends(verify_token)):
    return [ResearchFolderResponse(**folder) for folder in research_workspace_service.list_folders(user)]


@router.post("/workspace/folders", response_model=ResearchFolderResponse, status_code=201)
async def create_research_folder(request: ResearchFolderCreate, user=Depends(verify_token)):
    try:
        return ResearchFolderResponse(**research_workspace_service.create_folder(user, request.name))
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/workspace/folders/{folder_id}", response_model=ResearchFolderResponse)
async def rename_research_folder(
    folder_id: str, request: ResearchFolderUpdate, user=Depends(verify_token)
):
    try:
        return ResearchFolderResponse(**research_workspace_service.rename_folder(user, folder_id, request.name))
    except WorkspaceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/workspace/folders/{folder_id}", status_code=204)
async def delete_research_folder(folder_id: str, user=Depends(verify_token)):
    try:
        research_workspace_service.delete_folder(user, folder_id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/workspace/items", response_model=list[ResearchItemResponse])
async def list_research_items(
    folder_id: str | None = None,
    search: str | None = None,
    tag: str | None = None,
    bookmarked: bool | None = None,
    user=Depends(verify_token),
):
    try:
        items = research_workspace_service.list_items(
            user, folder_id=folder_id, search=search, tag=tag, bookmarked=bookmarked
        )
        return [ResearchItemResponse(**item) for item in items]
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/workspace/items", response_model=ResearchItemResponse, status_code=201)
async def create_research_item(request: ResearchItemCreate, user=Depends(verify_token)):
    try:
        return ResearchItemResponse(
            **research_workspace_service.create_item(user, request.model_dump())
        )
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/workspace/items/{item_id}", response_model=ResearchItemResponse)
async def get_research_item(item_id: str, user=Depends(verify_token)):
    try:
        return ResearchItemResponse(**research_workspace_service.get_item(user, item_id))
    except WorkspaceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/workspace/items/{item_id}", response_model=ResearchItemResponse)
async def update_research_item(
    item_id: str, request: ResearchItemUpdate, user=Depends(verify_token)
):
    try:
        return ResearchItemResponse(
            **research_workspace_service.update_item(user, item_id, request.model_dump(exclude_unset=True))
        )
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/workspace/items/{item_id}", status_code=204)
async def delete_research_item(item_id: str, user=Depends(verify_token)):
    try:
        research_workspace_service.delete_item(user, item_id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/workspace/folders/{folder_id}/export")
async def export_research_folder(
    folder_id: str, format: str = "docx", user=Depends(verify_token)
):
    try:
        filename = research_workspace_service.export_folder(user, folder_id, format.lower())
        media_type = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if format.lower() == "docx" else "application/pdf"
        )
        return FileResponse(filename, media_type=media_type, filename=filename.name)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/health")
async def health_check():
    return {"status": "healthy"}
