"""Tests for draft serialization, v1 migration, path traversal prevention, and atomic storage."""

import pytest

from src import packet_storage


def test_sanitize_draft_id_rejects_traversal():
    assert packet_storage._sanitize_draft_id("valid_draft-01") == "valid_draft-01"
    for bad in ("../catalog", "../../etc/passwd", "...", ""):
        with pytest.raises(ValueError):
            packet_storage._sanitize_draft_id(bad)


def test_serialize_and_deserialize_round_trip(tmp_path):
    md_file = tmp_path / "sec.md"
    md_file.write_text("sample md", encoding="utf-8")
    chapters_map = {
        5: {
            "chapter_num": 5,
            "sections": [
                {"section_code": "1.1", "title": "Limits on Freedom", "md_file": "sec.md"}
            ],
        }
    }
    pages = [
        {
            "page_mode": "standalone",
            "blocks": [
                {
                    "section_meta": {"chapter_num": 5, "section_code": "1.1", "title": "Limits on Freedom"},
                    "strategy_type": "central_idea",
                    "strategy_code": "ci_01_subheading_gist",
                    "is_scaffolded": False,
                }
            ],
        }
    ]
    draft = packet_storage.serialize_packet_draft(
        name="Ch5 Packet",
        tray_pages=pages,
        chapter_num=5,
        include_cover=True,
        cover_style="central_idea_tracker",
        footer_style="gb_01_points_stamp",
        handout_language="en",
        draft_id="draft_test_1",
    )
    assert draft["schema_version"] == packet_storage.DRAFT_SCHEMA_VERSION
    res = packet_storage.deserialize_packet_draft(
        draft, chapters_map, resolve_md_fn=lambda p: tmp_path / str(p)
    )
    assert res["warnings"] == []
    assert len(res["tray_pages"]) == 1
    blk = res["tray_pages"][0]["blocks"][0]
    assert blk["strategy_code"] == "ci_01_subheading_gist"
    assert blk["raw_passage_md"] == "sample md"


def test_deserialize_migrates_v1_flat_pages(tmp_path):
    md_file = tmp_path / "sec.md"
    md_file.write_text("legacy md", encoding="utf-8")
    chapters_map = {
        5: {
            "chapter_num": 5,
            "sections": [
                {"section_code": "1.1", "title": "Limits on Freedom", "md_file": "sec.md"}
            ],
        }
    }
    v1_draft = {
        "draft_id": "legacy_1",
        "chapter_num": 5,
        "pages": [
            {
                "section_meta": {"chapter_num": 5, "section_code": "1.1"},
                "strategy_type": "twr",
                "strategy_code": "twr_because_but_so",
                "is_scaffolded": True,
            }
        ],
    }
    res = packet_storage.deserialize_packet_draft(
        v1_draft, chapters_map, resolve_md_fn=lambda p: tmp_path / str(p)
    )
    assert res["warnings"] == []
    assert len(res["tray_pages"]) == 1
    blk = res["tray_pages"][0]["blocks"][0]
    assert blk["is_scaffolded"] is True
    assert blk["raw_passage_md"] == "legacy md"


def test_atomic_save_load_delete_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(packet_storage, "LOCAL_DRAFTS_DIR", tmp_path)
    draft = {
        "draft_id": "unit_test_draft",
        "name": "Unit Test",
        "chapter_num": 5,
        "pages": [],
    }
    res = packet_storage.save_packet_draft(draft, sync_drive=False)
    assert res["saved_local"] is True
    assert (tmp_path / "unit_test_draft.json").exists()
    assert not list(tmp_path.glob("*.tmp"))

    loaded = packet_storage.load_packet_draft("unit_test_draft")
    assert loaded["name"] == "Unit Test"

    deleted = packet_storage.delete_packet_draft("unit_test_draft")
    assert deleted["deleted_local"] is True
    assert not (tmp_path / "unit_test_draft.json").exists()
