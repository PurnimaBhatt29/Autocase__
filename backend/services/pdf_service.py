"""
PDF Upload & Analysis Service
Handles: text extraction, chunking, embedding, ChromaDB storage, deletion.
Uses PyMuPDF (fitz) with pdfplumber as fallback.
"""

import os
import uuid
import logging
import hashlib
from datetime import datetime
from typing import List, Dict, Tuple
from pathlib import Path

from rag.ingestion.document_processor import document_processor
from rag.embeddings.embedding_service import embedding_service
from rag.retrieval.vector_store import vector_store

logger = logging.getLogger(__name__)

# ── Storage config ────────────────────────────────────────────────────────────
UPLOAD_DIR = Path("uploads/pdfs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE_MB = 20
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_MIME = {"application/pdf"}


class PDFService:
    """Handles all PDF lifecycle: upload → extract → chunk → embed → store → delete."""

    # ── File management ───────────────────────────────────────────────────────

    def validate_file(self, filename: str, content: bytes) -> Tuple[bool, str]:
        """Validate filename and size. Returns (is_valid, error_message)."""
        if not filename.lower().endswith(".pdf"):
            return False, "Only PDF files are accepted."
        if len(content) > MAX_FILE_SIZE_BYTES:
            return False, f"File exceeds {MAX_FILE_SIZE_MB} MB limit."
        if len(content) < 4:
            return False, "File is too small to be a valid PDF."
        # Check PDF magic bytes
        if not content[:4] == b"%PDF":
            return False, "File does not appear to be a valid PDF."
        return True, ""

    def sanitize_filename(self, filename: str) -> str:
        """Remove path separators and limit length."""
        safe = Path(filename).name
        safe = "".join(c for c in safe if c.isalnum() or c in "._- ")
        return safe[:120] or "document.pdf"

    def _file_hash(self, content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()[:16]

    def save_file(self, filename: str, content: bytes) -> Tuple[str, str]:
        """
        Save PDF to disk with a unique ID prefix to avoid collisions.
        Returns (doc_id, saved_path).
        """
        doc_id = str(uuid.uuid4())
        safe_name = self.sanitize_filename(filename)
        save_path = UPLOAD_DIR / f"{doc_id}_{safe_name}"
        save_path.write_bytes(content)
        logger.info(f"[PDF] Saved: {save_path} ({len(content)//1024} KB)")
        return doc_id, str(save_path)

    # ── Text extraction ───────────────────────────────────────────────────────

    def extract_text(self, file_path: str) -> List[Dict]:
        """
        Extract text page-by-page from a PDF.
        Returns list of {page_num, text} dicts.
        Tries PyMuPDF first, falls back to pdfplumber.
        """
        pages = []

        # ── Primary: PyMuPDF ──────────────────────────────────────────────
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text").strip()
                if text:
                    pages.append({"page_num": page_num + 1, "text": text})
            doc.close()
            logger.info(f"[PDF] PyMuPDF extracted {len(pages)} pages from {file_path}")
            return pages
        except ImportError:
            logger.warning("[PDF] PyMuPDF not installed, falling back to pdfplumber.")
        except Exception as e:
            logger.warning(f"[PDF] PyMuPDF failed: {e}, falling back to pdfplumber.")

        # ── Fallback: pdfplumber ──────────────────────────────────────────
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text() or ""
                    text = text.strip()
                    if text:
                        pages.append({"page_num": page_num, "text": text})
            logger.info(f"[PDF] pdfplumber extracted {len(pages)} pages from {file_path}")
            return pages
        except ImportError:
            raise RuntimeError("Neither PyMuPDF nor pdfplumber is installed. Run: pip install pymupdf pdfplumber")
        except Exception as e:
            raise RuntimeError(f"PDF text extraction failed: {e}")

    # ── Ingestion ─────────────────────────────────────────────────────────────

    def ingest_pdf(self, doc_id: str, filename: str, file_path: str) -> Dict:
        """
        Full ingestion pipeline:
        extract → chunk → embed → store in ChromaDB.
        Returns summary dict.
        """
        upload_time = datetime.utcnow().isoformat()
        pages = self.extract_text(file_path)

        if not pages:
            raise ValueError("No readable text found in this PDF. It may be scanned or image-based.")

        all_chunks_stored = 0
        all_ids = []

        for page_data in pages:
            page_num = page_data["page_num"]
            metadata: Dict = {
                "source": "PDF Upload",
                "doc_id": doc_id,
                "filename": filename,
                "upload_time": upload_time,
                "page_num": page_num,
            }

            chunks = document_processor.process_document(page_data["text"], metadata)
            if not chunks:
                continue

            texts = [c["text"] for c in chunks]
            metas = [c["metadata"] for c in chunks]

            try:
                embeddings = embedding_service.generate_embeddings_batch(texts)
                ids = vector_store.add_documents(
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metas,
                )
                all_ids.extend(ids)
                all_chunks_stored += len(ids)
            except Exception as e:
                logger.error(f"[PDF] Embedding/storage error on page {page_num}: {e}")

        logger.info(f"[PDF] Ingested '{filename}': {len(pages)} pages, {all_chunks_stored} chunks stored.")
        return {
            "doc_id": doc_id,
            "filename": filename,
            "pages_extracted": len(pages),
            "chunks_stored": all_chunks_stored,
            "upload_time": upload_time,
        }

    # ── Deletion ──────────────────────────────────────────────────────────────

    def delete_pdf(self, doc_id: str) -> Dict:
        """
        Remove all ChromaDB vectors for this doc_id and delete the file from disk.
        Returns summary of what was deleted.
        """
        col = vector_store.collection
        chunks_deleted = 0
        file_deleted = False

        # ── Remove from ChromaDB ──────────────────────────────────────────
        try:
            results = col.get(where={"doc_id": doc_id})
            ids_to_delete = results.get("ids", [])
            if ids_to_delete:
                col.delete(ids=ids_to_delete)
                chunks_deleted = len(ids_to_delete)
                logger.info(f"[PDF] Deleted {chunks_deleted} ChromaDB chunks for doc_id={doc_id}")
            else:
                logger.warning(f"[PDF] No ChromaDB chunks found for doc_id={doc_id}")
        except Exception as e:
            logger.error(f"[PDF] ChromaDB deletion error: {e}")

        # ── Remove file from disk ─────────────────────────────────────────
        try:
            for f in UPLOAD_DIR.iterdir():
                if f.name.startswith(doc_id):
                    f.unlink()
                    file_deleted = True
                    logger.info(f"[PDF] Deleted file: {f}")
                    break
        except Exception as e:
            logger.error(f"[PDF] File deletion error: {e}")

        return {
            "doc_id": doc_id,
            "chunks_deleted": chunks_deleted,
            "file_deleted": file_deleted,
        }

    # ── List uploaded PDFs ────────────────────────────────────────────────────

    def list_pdfs(self) -> List[Dict]:
        """
        List all uploaded PDFs by scanning ChromaDB metadata.
        Returns one entry per unique doc_id.
        """
        try:
            col = vector_store.collection
            results = col.get(include=["metadatas"])
            seen: Dict[str, Dict] = {}

            for meta in results.get("metadatas", []):
                if not meta:
                    continue
                doc_id = meta.get("doc_id")
                if not doc_id or doc_id in seen:
                    continue
                if meta.get("source") != "PDF Upload":
                    continue
                seen[doc_id] = {
                    "doc_id": doc_id,
                    "filename": meta.get("filename", "unknown.pdf"),
                    "upload_time": meta.get("upload_time", ""),
                }

            return list(seen.values())
        except Exception as e:
            logger.error(f"[PDF] list_pdfs error: {e}")
            return []


pdf_service = PDFService()
