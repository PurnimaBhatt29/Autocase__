"""Integration-style unit tests for saved searches & history services (uses temp DB)."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest

# Point to a temp DB for testing
os.environ["SQLITE_DB_PATH"] = tempfile.mktemp(suffix=".db")

from database.migrations import run_migrations
from services.saved_searches_service import SavedSearchesService
from services.research_history_service import ResearchHistoryService


@pytest.fixture(autouse=True)
def setup_db():
    run_migrations()
    yield


def test_saved_search_crud():
    svc = SavedSearchesService()
    record = svc.save_search("Article 21", user_id="user1", label="My search")
    assert record["id"]
    assert record["query"] == "Article 21"
    assert record["label"] == "My search"

    results = svc.list_searches(user_id="user1")
    assert len(results) == 1

    deleted = svc.delete_search(record["id"], user_id="user1")
    assert deleted

    results_after = svc.list_searches(user_id="user1")
    assert len(results_after) == 0


def test_research_history_record_and_paginate():
    svc = ResearchHistoryService()
    for i in range(5):
        svc.record(
            query=f"query {i}",
            response=f"response {i}",
            sources=[],
            user_id="user2",
        )

    page = svc.list_history(user_id="user2", page=1, page_size=3)
    assert page["total"] == 5
    assert page["pages"] == 2
    assert len(page["items"]) == 3


def test_history_delete():
    svc = ResearchHistoryService()
    r = svc.record("test query", "test response", [], user_id="user3")
    assert svc.get_session(r["id"], "user3") is not None

    deleted = svc.delete_record(r["id"], "user3")
    assert deleted
    assert svc.get_session(r["id"], "user3") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
