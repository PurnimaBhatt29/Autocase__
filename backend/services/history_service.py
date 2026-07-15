"""
Chat History Service — persists conversations in Supabase.

Table schema (run in Supabase SQL editor):

    create table if not exists chat_sessions (
        id          uuid primary key default gen_random_uuid(),
        user_id     text not null,
        title       text not null default 'New Chat',
        created_at  timestamptz not null default now(),
        updated_at  timestamptz not null default now()
    );

    create table if not exists chat_messages (
        id          uuid primary key default gen_random_uuid(),
        session_id  uuid not null references chat_sessions(id) on delete cascade,
        role        text not null check (role in ('user','assistant')),
        content     text not null,
        created_at  timestamptz not null default now(),
        doc_id      text        -- optional: linked uploaded PDF
    );

    create index on chat_messages(session_id);
    create index on chat_sessions(user_id, updated_at desc);
"""

import logging
import os
import requests
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
# Falls back to anon key for environments where only anon key is set
SUPABASE_KEY = SUPABASE_SERVICE_KEY or os.getenv("SUPABASE_ANON_KEY", "")


def _headers() -> Dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


def _rest(path: str) -> str:
    return f"{SUPABASE_URL}/rest/v1/{path}"


class HistoryService:
    """CRUD for chat sessions and messages via Supabase REST API."""

    # ── Sessions ──────────────────────────────────────────────────────────────

    def create_session(self, user_id: str, title: str = "New Chat") -> Optional[Dict]:
        """Create a new chat session and return it."""
        try:
            resp = requests.post(
                _rest("chat_sessions"),
                headers=_headers(),
                json={"user_id": user_id, "title": title},
                timeout=5,
            )
            resp.raise_for_status()
            data = resp.json()
            return data[0] if data else None
        except Exception as e:
            logger.error(f"[History] create_session error: {e}")
            return None

    def list_sessions(self, user_id: str) -> List[Dict]:
        """Return all sessions for a user, newest first."""
        try:
            resp = requests.get(
                _rest("chat_sessions"),
                headers=_headers(),
                params={
                    "user_id": f"eq.{user_id}",
                    "order": "updated_at.desc",
                    "limit": "50",
                    "select": "id,title,created_at,updated_at",
                },
                timeout=5,
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"[History] list_sessions error: {e}")
            return []

    def rename_session(self, session_id: str, user_id: str, title: str) -> bool:
        """Rename a session title."""
        try:
            resp = requests.patch(
                _rest("chat_sessions"),
                headers=_headers(),
                params={"id": f"eq.{session_id}", "user_id": f"eq.{user_id}"},
                json={"title": title, "updated_at": "now()"},
                timeout=5,
            )
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"[History] rename_session error: {e}")
            return False

    def delete_session(self, session_id: str, user_id: str) -> bool:
        """Delete a session and all its messages (cascade)."""
        try:
            resp = requests.delete(
                _rest("chat_sessions"),
                headers=_headers(),
                params={"id": f"eq.{session_id}", "user_id": f"eq.{user_id}"},
                timeout=5,
            )
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"[History] delete_session error: {e}")
            return False

    # ── Messages ──────────────────────────────────────────────────────────────

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        doc_id: Optional[str] = None,
    ) -> Optional[Dict]:
        """Append a message to a session."""
        try:
            payload: Dict = {
                "session_id": session_id,
                "role": role,
                "content": content,
            }
            if doc_id:
                payload["doc_id"] = doc_id

            resp = requests.post(
                _rest("chat_messages"),
                headers=_headers(),
                json=payload,
                timeout=5,
            )
            resp.raise_for_status()
            # Bump session updated_at
            requests.patch(
                _rest("chat_sessions"),
                headers=_headers(),
                params={"id": f"eq.{session_id}"},
                json={"updated_at": "now()"},
                timeout=3,
            )
            data = resp.json()
            return data[0] if data else None
        except Exception as e:
            logger.error(f"[History] save_message error: {e}")
            return None

    def get_messages(self, session_id: str) -> List[Dict]:
        """Return all messages for a session, ordered by created_at."""
        try:
            resp = requests.get(
                _rest("chat_messages"),
                headers=_headers(),
                params={
                    "session_id": f"eq.{session_id}",
                    "order": "created_at.asc",
                    "select": "id,role,content,created_at,doc_id",
                },
                timeout=5,
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"[History] get_messages error: {e}")
            return []

    def auto_title(self, first_message: str) -> str:
        """Generate a session title from the first user message (first 60 chars)."""
        title = first_message.strip().replace("\n", " ")
        return title[:60] + ("..." if len(title) > 60 else "")


history_service = HistoryService()
