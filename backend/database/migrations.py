"""
AutoCase Database Migration Script
Creates SQLite tables for Saved Searches and Research History.
Run once before starting the backend.
"""
import sqlite3
import os
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.getenv("SQLITE_DB_PATH", "./autocase.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def run_migrations():
    conn = get_connection()
    cur = conn.cursor()

    # ── Saved Searches ───────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS saved_searches (
            id          TEXT PRIMARY KEY,
            user_id     TEXT,
            query       TEXT NOT NULL,
            filters     TEXT,           -- JSON blob
            label       TEXT,
            created_at  TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_saved_searches_user
        ON saved_searches(user_id, created_at DESC)
    """)

    # ── Research History ─────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS research_history (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            user_id         TEXT,
            query           TEXT NOT NULL,
            response        TEXT NOT NULL,
            sources         TEXT,       -- JSON blob
            retrieval_meta  TEXT,       -- JSON blob (scores, BM25, etc.)
            created_at      TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_research_history_user
        ON research_history(user_id, created_at DESC)
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_research_history_session
        ON research_history(session_id)
    """)

    conn.commit()
    conn.close()
    logger.info(f"[DB] Migrations complete. DB at: {DB_PATH}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_migrations()
