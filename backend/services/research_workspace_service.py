"""Private, user-scoped storage for saved AutoCase research.

The workspace is deliberately independent from Chroma.  Saving a research item
never adds it to the public legal retrieval corpus or exposes it to another
user.  Production deployments can set WORKSPACE_DB_PATH to a mounted volume or
replace this adapter with the same tables in a managed database.
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from services.config import config


class WorkspaceError(ValueError):
    """A user-visible validation or ownership error in the private workspace."""


class ResearchWorkspaceService:
    VALID_ITEM_TYPES = {
        "case_research",
        "case_comparison",
        "legal_provision",
        "document_analysis",
        "research_note",
        "research",
    }

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path or config.WORKSPACE_DB_PATH).expanduser()
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.db_path), timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _database(self):
        """Commit each short request transaction and release its SQLite handle."""
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize_schema(self) -> None:
        with self._database() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS research_folders (
                    folder_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS research_items (
                    item_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    folder_id TEXT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    item_type TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    note TEXT NOT NULL DEFAULT '',
                    bookmarked INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(folder_id) REFERENCES research_folders(folder_id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_research_folders_user
                    ON research_folders(user_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_research_items_user
                    ON research_items(user_id, updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_research_items_folder
                    ON research_items(user_id, folder_id, updated_at DESC);
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _user_id(user: dict) -> str:
        value = str((user or {}).get("sub") or "").strip()
        if not value:
            raise WorkspaceError("A signed-in user is required to use the research workspace.")
        return value[:255]

    @staticmethod
    def _text(value: Any, field: str, maximum: int, *, required: bool = True) -> str:
        text = str(value or "").strip()
        if required and not text:
            raise WorkspaceError(f"{field} cannot be empty.")
        if len(text) > maximum:
            raise WorkspaceError(f"{field} is too long.")
        return text

    @classmethod
    def _tags(cls, values: Any) -> list[str]:
        if not isinstance(values, list):
            raise WorkspaceError("Tags must be a list.")
        cleaned: list[str] = []
        seen: set[str] = set()
        for value in values:
            tag = cls._text(value, "A tag", 40)
            tag_key = tag.casefold()
            if tag_key not in seen:
                cleaned.append(tag)
                seen.add(tag_key)
        if len(cleaned) > 12:
            raise WorkspaceError("Use no more than 12 tags per item.")
        return cleaned

    @staticmethod
    def _sources(values: Any) -> list[dict]:
        if not isinstance(values, list):
            raise WorkspaceError("Sources must be a list.")
        sanitized: list[dict] = []
        for source in values[:30]:
            if not isinstance(source, dict):
                continue
            item: dict[str, str] = {}
            for key in ("title", "case_name", "act_name", "source", "url", "location", "excerpt"):
                value = str(source.get(key) or "").strip()
                if value:
                    item[key] = value[:4000] if key == "excerpt" else value[:1000]
            if item:
                sanitized.append(item)
        return sanitized

    @staticmethod
    def _loads(value: str, fallback: Any) -> Any:
        try:
            decoded = json.loads(value)
            return decoded if isinstance(decoded, type(fallback)) else fallback
        except (TypeError, json.JSONDecodeError):
            return fallback

    def _folder_for_user(self, connection: sqlite3.Connection, user_id: str, folder_id: str) -> sqlite3.Row:
        folder = connection.execute(
            "SELECT folder_id, user_id, name, created_at FROM research_folders WHERE folder_id = ? AND user_id = ?",
            (folder_id, user_id),
        ).fetchone()
        if not folder:
            raise WorkspaceError("That folder is not available in your workspace.")
        return folder

    def _item_for_user(self, connection: sqlite3.Connection, user_id: str, item_id: str) -> sqlite3.Row:
        item = connection.execute(
            "SELECT * FROM research_items WHERE item_id = ? AND user_id = ?",
            (item_id, user_id),
        ).fetchone()
        if not item:
            raise WorkspaceError("That saved research item was not found in your workspace.")
        return item

    def _serialize_item(self, item: sqlite3.Row) -> dict:
        return {
            "item_id": item["item_id"],
            "title": item["title"],
            "content": item["content"],
            "item_type": item["item_type"],
            "sources": self._loads(item["sources_json"], []),
            "folder_id": item["folder_id"],
            "tags": self._loads(item["tags_json"], []),
            "note": item["note"],
            "bookmarked": bool(item["bookmarked"]),
            "created_at": item["created_at"],
            "updated_at": item["updated_at"],
        }

    def list_folders(self, user: dict) -> list[dict]:
        user_id = self._user_id(user)
        with self._database() as connection:
            rows = connection.execute(
                """
                SELECT folder_id, name, created_at,
                       (SELECT COUNT(*) FROM research_items i
                        WHERE i.folder_id = f.folder_id AND i.user_id = f.user_id) AS item_count
                FROM research_folders f
                WHERE user_id = ?
                ORDER BY LOWER(name), created_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_folder(self, user: dict, name: str) -> dict:
        user_id = self._user_id(user)
        clean_name = self._text(name, "Folder name", 80)
        folder = {
            "folder_id": str(uuid.uuid4()),
            "name": clean_name,
            "created_at": self._now(),
            "item_count": 0,
        }
        with self._database() as connection:
            duplicate = connection.execute(
                "SELECT 1 FROM research_folders WHERE user_id = ? AND LOWER(name) = LOWER(?)",
                (user_id, clean_name),
            ).fetchone()
            if duplicate:
                raise WorkspaceError("You already have a folder with that name.")
            connection.execute(
                "INSERT INTO research_folders(folder_id, user_id, name, created_at) VALUES (?, ?, ?, ?)",
                (folder["folder_id"], user_id, folder["name"], folder["created_at"]),
            )
        return folder

    def rename_folder(self, user: dict, folder_id: str, name: str) -> dict:
        user_id = self._user_id(user)
        clean_name = self._text(name, "Folder name", 80)
        with self._database() as connection:
            self._folder_for_user(connection, user_id, folder_id)
            duplicate = connection.execute(
                "SELECT 1 FROM research_folders WHERE user_id = ? AND LOWER(name) = LOWER(?) AND folder_id != ?",
                (user_id, clean_name, folder_id),
            ).fetchone()
            if duplicate:
                raise WorkspaceError("You already have a folder with that name.")
            connection.execute(
                "UPDATE research_folders SET name = ? WHERE folder_id = ? AND user_id = ?",
                (clean_name, folder_id, user_id),
            )
            folder = self._folder_for_user(connection, user_id, folder_id)
            count = connection.execute(
                "SELECT COUNT(*) AS count FROM research_items WHERE user_id = ? AND folder_id = ?",
                (user_id, folder_id),
            ).fetchone()["count"]
        return {**dict(folder), "item_count": count}

    def delete_folder(self, user: dict, folder_id: str) -> bool:
        user_id = self._user_id(user)
        with self._database() as connection:
            self._folder_for_user(connection, user_id, folder_id)
            connection.execute(
                "DELETE FROM research_folders WHERE folder_id = ? AND user_id = ?",
                (folder_id, user_id),
            )
        return True

    def create_item(self, user: dict, payload: dict) -> dict:
        user_id = self._user_id(user)
        title = self._text(payload.get("title"), "Title", 180)
        content = self._text(payload.get("content"), "Research content", config.MAX_WORKSPACE_CONTENT_CHARS)
        item_type = self._text(payload.get("item_type") or "research", "Item type", 40)
        if item_type not in self.VALID_ITEM_TYPES:
            item_type = "research"
        folder_id = payload.get("folder_id") or None
        tags = self._tags(payload.get("tags", []))
        note = self._text(payload.get("note", ""), "Note", 20000, required=False)
        sources = self._sources(payload.get("sources", []))
        bookmarked = bool(payload.get("bookmarked", True))
        now = self._now()
        item_id = str(uuid.uuid4())
        with self._database() as connection:
            count = connection.execute(
                "SELECT COUNT(*) AS count FROM research_items WHERE user_id = ?", (user_id,)
            ).fetchone()["count"]
            if count >= config.MAX_WORKSPACE_ITEMS_PER_USER:
                raise WorkspaceError("Your research workspace is full. Remove an item before saving another.")
            if folder_id:
                self._folder_for_user(connection, user_id, folder_id)
            connection.execute(
                """
                INSERT INTO research_items(
                    item_id, user_id, folder_id, title, content, item_type,
                    sources_json, tags_json, note, bookmarked, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id, user_id, folder_id, title, content, item_type,
                    json.dumps(sources), json.dumps(tags), note, int(bookmarked), now, now,
                ),
            )
            item = self._item_for_user(connection, user_id, item_id)
        return self._serialize_item(item)

    def list_items(
        self,
        user: dict,
        *,
        folder_id: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        bookmarked: Optional[bool] = None,
    ) -> list[dict]:
        user_id = self._user_id(user)
        clauses = ["user_id = ?"]
        values: list[Any] = [user_id]
        if folder_id:
            clauses.append("folder_id = ?")
            values.append(folder_id)
        if bookmarked is not None:
            clauses.append("bookmarked = ?")
            values.append(int(bookmarked))
        if search and search.strip():
            needle = self._text(search, "Search term", 120).lower()
            clauses.append("(LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(note) LIKE ?)")
            values.extend([f"%{needle}%", f"%{needle}%", f"%{needle}%"])
        with self._database() as connection:
            rows = connection.execute(
                f"SELECT * FROM research_items WHERE {' AND '.join(clauses)} ORDER BY updated_at DESC",
                values,
            ).fetchall()
        items = [self._serialize_item(row) for row in rows]
        if tag and tag.strip():
            sought = tag.strip().casefold()
            items = [item for item in items if any(value.casefold() == sought for value in item["tags"])]
        return items

    def get_item(self, user: dict, item_id: str) -> dict:
        user_id = self._user_id(user)
        with self._database() as connection:
            item = self._item_for_user(connection, user_id, item_id)
        return self._serialize_item(item)

    def update_item(self, user: dict, item_id: str, changes: dict) -> dict:
        user_id = self._user_id(user)
        allowed: dict[str, Any] = {}
        if "title" in changes:
            allowed["title"] = self._text(changes["title"], "Title", 180)
        if "note" in changes:
            allowed["note"] = self._text(changes["note"], "Note", 20000, required=False)
        if "tags" in changes:
            allowed["tags_json"] = json.dumps(self._tags(changes["tags"]))
        if "bookmarked" in changes:
            allowed["bookmarked"] = int(bool(changes["bookmarked"]))
        if "folder_id" in changes:
            allowed["folder_id"] = changes["folder_id"] or None
        if not allowed:
            raise WorkspaceError("No research item changes were provided.")
        allowed["updated_at"] = self._now()
        with self._database() as connection:
            self._item_for_user(connection, user_id, item_id)
            if allowed.get("folder_id"):
                self._folder_for_user(connection, user_id, allowed["folder_id"])
            assignments = ", ".join(f"{column} = ?" for column in allowed)
            connection.execute(
                f"UPDATE research_items SET {assignments} WHERE item_id = ? AND user_id = ?",
                [*allowed.values(), item_id, user_id],
            )
            item = self._item_for_user(connection, user_id, item_id)
        return self._serialize_item(item)

    def delete_item(self, user: dict, item_id: str) -> bool:
        user_id = self._user_id(user)
        with self._database() as connection:
            self._item_for_user(connection, user_id, item_id)
            connection.execute(
                "DELETE FROM research_items WHERE item_id = ? AND user_id = ?",
                (item_id, user_id),
            )
        return True

    @staticmethod
    def _safe_filename(value: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")
        return (safe or "research_workspace")[:60]

    @staticmethod
    def _content_paragraphs(value: str) -> list[str]:
        return [paragraph.strip() for paragraph in value.split("\n\n") if paragraph.strip()]

    def export_folder(self, user: dict, folder_id: str, output_format: str) -> Path:
        if output_format not in {"docx", "pdf"}:
            raise WorkspaceError("Export format must be DOCX or PDF.")
        user_id = self._user_id(user)
        with self._database() as connection:
            folder = self._folder_for_user(connection, user_id, folder_id)
        items = self.list_items(user, folder_id=folder_id)
        if not items:
            raise WorkspaceError("Save at least one item in this folder before exporting it.")

        output_dir = Path("exports")
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{self._safe_filename(folder['name'])}_research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{output_format}"
        output_path = output_dir / filename
        if output_format == "docx":
            self._export_docx(output_path, folder["name"], items)
        else:
            self._export_pdf(output_path, folder["name"], items)
        return output_path

    @staticmethod
    def _append_sources_docx(document: Document, sources: list[dict]) -> None:
        if not sources:
            return
        document.add_paragraph("Saved sources", style="Heading 2")
        for source in sources:
            label = source.get("case_name") or source.get("act_name") or source.get("title") or source.get("location") or "Source"
            url = source.get("url")
            excerpt = source.get("excerpt")
            text = label + (f" - {url}" if url else "") + (f"\n{excerpt}" if excerpt else "")
            document.add_paragraph(text, style="List Bullet")

    def _export_docx(self, output_path: Path, folder_name: str, items: list[dict]) -> None:
        document = Document()
        document.add_heading(f"AutoCase Research Workspace {folder_name}", 0)
        document.add_paragraph("Saved research, notes, and source links")
        for item in items:
            document.add_heading(item["title"], 1)
            document.add_paragraph(f"Type: {item['item_type'].replace('_', ' ')} | Saved: {item['created_at']}")
            if item["tags"]:
                document.add_paragraph("Tags: " + ", ".join(item["tags"]))
            if item["note"]:
                document.add_heading("Research note", 2)
                document.add_paragraph(item["note"])
            document.add_heading("Saved research", 2)
            for paragraph in self._content_paragraphs(item["content"]):
                document.add_paragraph(paragraph)
            self._append_sources_docx(document, item["sources"])
        document.save(output_path)

    @staticmethod
    def _paragraph_for_pdf(text: str, style) -> Paragraph:
        escaped = escape(text).replace("\n", "<br/>")
        return Paragraph(escaped, style)

    def _export_pdf(self, output_path: Path, folder_name: str, items: list[dict]) -> None:
        document = SimpleDocTemplate(
            str(output_path), pagesize=letter,
            rightMargin=0.7 * inch, leftMargin=0.7 * inch,
            topMargin=0.7 * inch, bottomMargin=0.7 * inch,
        )
        styles = getSampleStyleSheet()
        story = [
            Paragraph(escape(f"AutoCase Research Workspace {folder_name}"), styles["Title"]),
            Spacer(1, 10),
            Paragraph("Saved research, notes, and source links", styles["Normal"]),
            Spacer(1, 14),
        ]
        for item in items:
            story.append(Paragraph(escape(item["title"]), styles["Heading1"]))
            story.append(Paragraph(escape(f"Type: {item['item_type'].replace('_', ' ')} | Saved: {item['created_at']}"), styles["Normal"]))
            if item["tags"]:
                story.append(Paragraph(escape("Tags: " + ", ".join(item["tags"])), styles["Normal"]))
            if item["note"]:
                story.append(Spacer(1, 6))
                story.append(Paragraph("Research note", styles["Heading2"]))
                story.append(self._paragraph_for_pdf(item["note"], styles["Normal"]))
            story.append(Spacer(1, 6))
            story.append(Paragraph("Saved research", styles["Heading2"]))
            for paragraph in self._content_paragraphs(item["content"]):
                story.append(self._paragraph_for_pdf(paragraph, styles["Normal"]))
                story.append(Spacer(1, 5))
            if item["sources"]:
                story.append(Paragraph("Saved sources", styles["Heading2"]))
                for source in item["sources"]:
                    label = source.get("case_name") or source.get("act_name") or source.get("title") or source.get("location") or "Source"
                    source_text = label + (f" - {source['url']}" if source.get("url") else "")
                    if source.get("excerpt"):
                        source_text += f"\n{source['excerpt']}"
                    story.append(self._paragraph_for_pdf(source_text, styles["Normal"]))
                    story.append(Spacer(1, 4))
            story.append(Spacer(1, 14))
        document.build(story)


research_workspace_service = ResearchWorkspaceService()
