"""
Research History Service
Stores every RAG research session and provides paginated retrieval.
"""
import uuid
import json
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict

from database.migrations import get_connection

logger = logging.getLogger(__name__)

PAGE_SIZE = 20


class ResearchHistoryService:
    # ── Create ──────────────────────────────────────────────────────────────
    def record(
        self,
        query: str,
        response: str,
        sources: List[Dict],
        retrieval_meta: Optional[Dict] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict:
        record_id = str(uuid.uuid4())
        session_id = session_id or str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO research_history
                    (id, session_id, user_id, query, response, sources, retrieval_meta, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    session_id,
                    user_id,
                    query,
                    response,
                    json.dumps(sources),
                    json.dumps(retrieval_meta) if retrieval_meta else None,
                    now,
                ),
            )
        logger.info(f"[History] Recorded session '{session_id}' for user '{user_id}'")
        return {
            "id": record_id,
            "session_id": session_id,
            "user_id": user_id,
            "query": query,
            "response": response,
            "sources": sources,
            "retrieval_meta": retrieval_meta,
            "created_at": now,
        }

    # ── List (paginated) ─────────────────────────────────────────────────────
    def list_history(
        self,
        user_id: Optional[str] = None,
        page: int = 1,
        page_size: int = PAGE_SIZE,
    ) -> Dict:
        offset = (max(page, 1) - 1) * page_size
        with get_connection() as conn:
            if user_id:
                total = conn.execute(
                    "SELECT COUNT(*) FROM research_history WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                rows = conn.execute(
                    """
                    SELECT id, session_id, user_id, query, response, sources,
                           retrieval_meta, created_at
                    FROM research_history
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (user_id, page_size, offset),
                ).fetchall()
            else:
                total = conn.execute(
                    "SELECT COUNT(*) FROM research_history"
                ).fetchone()[0]
                rows = conn.execute(
                    """
                    SELECT id, session_id, user_id, query, response, sources,
                           retrieval_meta, created_at
                    FROM research_history
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (page_size, offset),
                ).fetchall()

        items = [self._row_to_dict(r) for r in rows]
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, (total + page_size - 1) // page_size),
        }

    # ── Get single session ───────────────────────────────────────────────────
    def get_session(self, record_id: str, user_id: Optional[str] = None) -> Optional[Dict]:
        with get_connection() as conn:
            if user_id:
                row = conn.execute(
                    """
                    SELECT * FROM research_history
                    WHERE id = ? AND user_id = ?
                    """,
                    (record_id, user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM research_history WHERE id = ?",
                    (record_id,),
                ).fetchone()
        return self._row_to_dict(row) if row else None

    # ── Delete ────────────────────────────────────────────────────────────────
    def delete_record(self, record_id: str, user_id: Optional[str] = None) -> bool:
        with get_connection() as conn:
            if user_id:
                cur = conn.execute(
                    "DELETE FROM research_history WHERE id = ? AND user_id = ?",
                    (record_id, user_id),
                )
            else:
                cur = conn.execute(
                    "DELETE FROM research_history WHERE id = ?",
                    (record_id,),
                )
        return cur.rowcount > 0

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _row_to_dict(self, row) -> Dict:
        return {
            "id": row["id"],
            "session_id": row["session_id"],
            "user_id": row["user_id"],
            "query": row["query"],
            "response": row["response"],
            "sources": json.loads(row["sources"]) if row["sources"] else [],
            "retrieval_meta": (
                json.loads(row["retrieval_meta"]) if row["retrieval_meta"] else None
            ),
            "created_at": row["created_at"],
        }


research_history_service = ResearchHistoryService()
