"""
Saved Searches Service
Handles create / list / delete of saved search queries.
"""
import uuid
import json
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict

from database.migrations import get_connection

logger = logging.getLogger(__name__)


class SavedSearchesService:
    # ── Create ──────────────────────────────────────────────────────────────
    def save_search(
        self,
        query: str,
        user_id: Optional[str] = None,
        filters: Optional[Dict] = None,
        label: Optional[str] = None,
    ) -> Dict:
        search_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        filters_json = json.dumps(filters) if filters else None

        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO saved_searches (id, user_id, query, filters, label, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (search_id, user_id, query, filters_json, label, now),
            )
        logger.info(f"[SavedSearch] Saved search '{search_id}' for user '{user_id}'")
        return self._as_dict(
            search_id, user_id, query, filters_json, label, now
        )

    # ── List ─────────────────────────────────────────────────────────────────
    def list_searches(
        self,
        user_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict]:
        with get_connection() as conn:
            if user_id:
                rows = conn.execute(
                    """
                    SELECT id, user_id, query, filters, label, created_at
                    FROM saved_searches
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (user_id, limit, offset),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, user_id, query, filters, label, created_at
                    FROM saved_searches
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (limit, offset),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    # ── Delete ────────────────────────────────────────────────────────────────
    def delete_search(self, search_id: str, user_id: Optional[str] = None) -> bool:
        with get_connection() as conn:
            if user_id:
                cur = conn.execute(
                    "DELETE FROM saved_searches WHERE id = ? AND user_id = ?",
                    (search_id, user_id),
                )
            else:
                cur = conn.execute(
                    "DELETE FROM saved_searches WHERE id = ?",
                    (search_id,),
                )
        deleted = cur.rowcount > 0
        logger.info(f"[SavedSearch] Delete '{search_id}': {deleted}")
        return deleted

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _as_dict(self, id, user_id, query, filters_json, label, created_at) -> Dict:
        return {
            "id": id,
            "user_id": user_id,
            "query": query,
            "filters": json.loads(filters_json) if filters_json else None,
            "label": label,
            "created_at": created_at,
        }

    def _row_to_dict(self, row) -> Dict:
        return self._as_dict(
            row["id"],
            row["user_id"],
            row["query"],
            row["filters"],
            row["label"],
            row["created_at"],
        )


saved_searches_service = SavedSearchesService()
