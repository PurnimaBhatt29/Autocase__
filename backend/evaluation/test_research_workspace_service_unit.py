"""Regression tests for user-scoped research folders and saved research.

Run from backend with:
    python -m evaluation.test_research_workspace_service_unit
"""

import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.research_workspace_service import ResearchWorkspaceService, WorkspaceError


USER_A = {"sub": "researcher-a"}
USER_B = {"sub": "researcher-b"}


def make_service():
    database = Path(__file__).with_name(f"_workspace_service_test_{uuid.uuid4().hex}.sqlite3")
    service = ResearchWorkspaceService(str(database))
    return database, service


def test_research_items_are_private_and_survive_folder_deletion_as_unfiled():
    database, service = make_service()
    try:
        folder = service.create_folder(USER_A, "Article 21")
        saved = service.create_item(
            USER_A,
            {
                "title": "Maneka Gandhi notes",
                "content": "The saved result is source grounded.",
                "item_type": "case_research",
                "folder_id": folder["folder_id"],
                "tags": ["Article 21", "due process"],
                "note": "Use for the constitutional law outline.",
                "sources": [{"case_name": "Maneka Gandhi", "url": "https://indiankanoon.org/"}],
                "bookmarked": True,
            },
        )

        assert service.list_items(USER_B) == []
        assert service.list_folders(USER_B) == []
        assert service.list_folders(USER_A)[0]["item_count"] == 1

        service.delete_folder(USER_A, folder["folder_id"])
        item_after_folder_delete = service.get_item(USER_A, saved["item_id"])
        assert item_after_folder_delete["folder_id"] is None
        assert item_after_folder_delete["sources"][0]["url"] == "https://indiankanoon.org/"
    finally:
        database.unlink(missing_ok=True)


def test_workspace_filters_and_updates_do_not_cross_user_boundary():
    database, service = make_service()
    try:
        first = service.create_item(
            USER_A,
            {
                "title": "Privacy research",
                "content": "Puttaswamy protects privacy.",
                "tags": ["Privacy"],
                "bookmarked": True,
            },
        )
        service.create_item(
            USER_A,
            {
                "title": "Unrelated note",
                "content": "A saved note.",
                "tags": ["Study"],
                "bookmarked": False,
            },
        )

        assert [item["title"] for item in service.list_items(USER_A, search="puttaswamy")] == ["Privacy research"]
        assert [item["title"] for item in service.list_items(USER_A, bookmarked=True)] == ["Privacy research"]

        updated = service.update_item(USER_A, first["item_id"], {"note": "Revise before exam.", "bookmarked": False})
        assert updated["note"] == "Revise before exam."
        assert updated["bookmarked"] is False

        try:
            service.get_item(USER_B, first["item_id"])
        except WorkspaceError:
            pass
        else:
            raise AssertionError("A different user must not read a saved research item.")
    finally:
        database.unlink(missing_ok=True)


def test_folder_export_contains_saved_research_in_both_supported_formats():
    database, service = make_service()
    exports = []
    try:
        folder = service.create_folder(USER_A, "Moot Court")
        service.create_item(
            USER_A,
            {
                "title": "Arguments for the petitioner",
                "content": "The saved legal research is retained with its source link.",
                "folder_id": folder["folder_id"],
                "tags": ["Moot"],
                "note": "Use this outline for oral submissions.",
                "sources": [{"title": "Verified judgment", "url": "https://indiankanoon.org/"}],
            },
        )
        for output_format in ("docx", "pdf"):
            exported = service.export_folder(USER_A, folder["folder_id"], output_format)
            exports.append(exported)
            assert exported.exists()
            assert exported.stat().st_size > 0
    finally:
        for exported in exports:
            exported.unlink(missing_ok=True)
        database.unlink(missing_ok=True)


if __name__ == "__main__":
    test_research_items_are_private_and_survive_folder_deletion_as_unfiled()
    test_workspace_filters_and_updates_do_not_cross_user_boundary()
    test_folder_export_contains_saved_research_in_both_supported_formats()
    print("Research workspace service tests passed")
