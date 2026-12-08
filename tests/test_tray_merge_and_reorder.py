"""Tests for tray drag-to-merge, drag-to-reorder, block splitting, and tray payload generation."""

from __future__ import annotations

import pytest

from src.packet_builder import (
    MAX_BLOCKS_PER_PAGE,
    build_packed_page_content,
    get_page_blocks,
    merge_tray_pages,
    reorder_tray_pages,
    split_block_to_standalone_page,
)
from src.packet_storage import deserialize_packet_draft, serialize_packet_draft
from src.preview_renderer import format_booklet_for_web
from src.ui.tray_component import MERGE_HOLD_MS, build_tray_component_payload


def _make_sec(code: str, title: str = "Sample Section", pages: str = "178-179") -> dict:
    return {
        "chapter_num": 5,
        "chapter_title": "The Road to Revolution",
        "section_code": code,
        "title": title,
        "printed_pages": pages,
        "start_page": pages.split("-")[0],
        "end_page": pages.split("-")[-1],
        "printed_main_idea": f"Main idea for section {code}.",
        "official_vocab": [
            {"word": "Proclamation", "definition": "An official public announcement issued by a ruler."}
        ],
    }


def _make_standalone_page(
    code: str,
    strategy_code: str = "ci_01_subheading_gist",
    strategy_type: str = "central_idea",
    is_scaffolded: bool = False,
) -> dict:
    sec = _make_sec(code)
    return {
        "page_mode": "standalone",
        "spread_id": "",
        "spread_side": "left",
        "major_section": code.split(".")[0],
        "blocks": [
            {
                "section_meta": sec,
                "strategy_type": strategy_type,
                "strategy_code": strategy_code,
                "is_scaffolded": is_scaffolded,
                "raw_passage_md": f"#### 1. First Subheading\nSample text for {code}.\n\n#### 2. Second Subheading\nMore text for {code}.",
                "cloze_density": "standard",
                "selected_paragraphs": None,
            }
        ],
    }


def test_merge_standalone_pages_higher_into_lower():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2"), _make_standalone_page("1.3")]
    merged, new_idx = merge_tray_pages(pages, source_idx=1, target_idx=0)

    assert len(pages) == 3  # original list is not mutated
    assert len(merged) == 2
    assert new_idx == 0
    assert merged[0]["page_mode"] == "packed"
    assert merged[0]["spread_id"] == ""
    assert merged[0]["spread_side"] == "left"
    assert [b["section_meta"]["section_code"] for b in merged[0]["blocks"]] == ["1.1", "1.2"]
    assert [b["section_meta"]["section_code"] for b in merged[1]["blocks"]] == ["1.3"]


def test_merge_standalone_pages_lower_into_higher():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2"), _make_standalone_page("1.3")]
    merged, new_idx = merge_tray_pages(pages, source_idx=0, target_idx=2)

    assert len(merged) == 2
    assert new_idx == 1
    assert [b["section_meta"]["section_code"] for b in merged[1]["blocks"]] == ["1.3", "1.1"]
    assert merged[1]["page_mode"] == "packed"


def test_merge_up_to_max_blocks_and_reject_overflow():
    pages = [
        _make_standalone_page("1.1"),
        _make_standalone_page("1.2"),
        _make_standalone_page("1.3"),
        _make_standalone_page("1.4"),
        _make_standalone_page("2.1"),
    ]
    pages, idx = merge_tray_pages(pages, source_idx=1, target_idx=0)
    pages, idx = merge_tray_pages(pages, source_idx=1, target_idx=idx)
    pages, idx = merge_tray_pages(pages, source_idx=1, target_idx=idx)
    assert len(pages) == 2
    assert len(get_page_blocks(pages[0])) == MAX_BLOCKS_PER_PAGE

    with pytest.raises(ValueError, match="at most 4"):
        merge_tray_pages(pages, source_idx=1, target_idx=0)


def test_merge_rejects_same_or_invalid_indices():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2")]
    with pytest.raises(ValueError):
        merge_tray_pages(pages, source_idx=0, target_idx=0)
    with pytest.raises(ValueError):
        merge_tray_pages(pages, source_idx=-1, target_idx=1)
    with pytest.raises(ValueError):
        merge_tray_pages(pages, source_idx=0, target_idx=5)


def test_reorder_tray_pages_forward_backward_and_noop():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2"), _make_standalone_page("1.3")]

    # Move page 0 to end (insert_idx=3 -> final index 2)
    res, new_idx, changed = reorder_tray_pages(pages, source_idx=0, insert_idx=3)
    assert changed is True
    assert new_idx == 2
    assert [p["blocks"][0]["section_meta"]["section_code"] for p in res] == ["1.2", "1.3", "1.1"]

    # Move page 2 to front (insert_idx=0 -> final index 0)
    res2, new_idx2, changed2 = reorder_tray_pages(pages, source_idx=2, insert_idx=0)
    assert changed2 is True
    assert new_idx2 == 0
    assert [p["blocks"][0]["section_meta"]["section_code"] for p in res2] == ["1.3", "1.1", "1.2"]

    # Adjacent no-ops (insert before self or right after self)
    _, idx_a, changed_a = reorder_tray_pages(pages, source_idx=1, insert_idx=1)
    _, idx_b, changed_b = reorder_tray_pages(pages, source_idx=1, insert_idx=2)
    assert changed_a is False and idx_a == 1
    assert changed_b is False and idx_b == 1


def test_split_block_to_standalone_page_reverts_mode():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2")]
    merged, _ = merge_tray_pages(pages, source_idx=1, target_idx=0)
    assert len(merged) == 1
    assert merged[0]["page_mode"] == "packed"

    split_pages, new_pg_idx = split_block_to_standalone_page(merged, page_idx=0, block_idx=1)
    assert len(split_pages) == 2
    assert new_pg_idx == 1
    assert split_pages[0]["page_mode"] == "standalone"
    assert split_pages[1]["page_mode"] == "standalone"
    assert split_pages[0]["blocks"][0]["section_meta"]["section_code"] == "1.1"
    assert split_pages[1]["blocks"][0]["section_meta"]["section_code"] == "1.2"


def test_tray_component_payload_reflects_combined_and_standalone_pages():
    pages = [
        _make_standalone_page("1.1"),
        _make_standalone_page("1.2", strategy_code="twr_because_but_so", strategy_type="twr", is_scaffolded=True),
        _make_standalone_page("1.3"),
    ]
    merged, _ = merge_tray_pages(pages, source_idx=1, target_idx=0)
    payload = build_tray_component_payload(merged, active_idx=1)

    assert payload["max_blocks"] == MAX_BLOCKS_PER_PAGE
    assert payload["merge_hold_ms"] == MERGE_HOLD_MS
    assert len(payload["pages"]) == 2

    p0 = payload["pages"][0]
    assert p0["status_label"] == "Combined"
    assert p0["block_count"] == 2
    assert p0["codes_disp"] == "1.1, 1.2"
    assert len(p0["mini_blocks"]) == 2
    assert p0["mini_blocks"][1]["is_scaffolded"] is True

    p1 = payload["pages"][1]
    assert p1["status_label"] == "Editing"
    assert p1["block_count"] == 1
    assert p1["is_active"] is True
    assert p1["can_delete"] is True


def test_merged_standalone_pages_compile_and_roundtrip_draft():
    pages = [_make_standalone_page("1.1"), _make_standalone_page("1.2")]
    merged, _ = merge_tray_pages(pages, source_idx=1, target_idx=0)

    compiled = build_packed_page_content(merged[0], lang="en")
    assert compiled["sec_codes"] == ["1.1", "1.2"]
    assert "[PACKED_PAGE_META: side=left | count=2]" in compiled["student_md"]
    html = format_booklet_for_web(compiled["student_md"])
    assert "[PACKED_PAGE_META" not in html
    assert "[PACKED_BLOCK_START" not in html

    draft = serialize_packet_draft(
        name="Merged Standalone Test",
        tray_pages=merged,
        chapter_num=5,
        packet_scope="Standalone Pages (1 Section / Page)",
    )
    chapters_map = {5: {"sections": [_make_sec("1.1"), _make_sec("1.2")]}}
    hydrated = deserialize_packet_draft(draft, chapters_map=chapters_map)
    assert len(hydrated["tray_pages"]) == 1
    assert hydrated["tray_pages"][0]["page_mode"] == "packed"
    assert len(hydrated["tray_pages"][0]["blocks"]) == 2
