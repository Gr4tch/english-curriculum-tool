"""Authentication hardening and UI navigation state tests."""

from unittest.mock import patch
import streamlit as st

from src.ui import auth, state


def test_get_expected_passcode_returns_empty_when_unset(monkeypatch):
    monkeypatch.delenv("APP_PASSCODE", raising=False)
    with patch.object(auth, "st") as mock_st:
        mock_st.secrets = {}
        assert auth.get_expected_passcode() == ""


def test_reset_chapter_state_clears_active_draft_id():
    st.session_state.clear()
    st.session_state["selected_ch_num"] = 5
    st.session_state["active_draft_id"] = "draft_123"
    st.session_state["tray_pages"] = [{"id": "p1"}]
    state.reset_chapter_state(6)
    assert st.session_state["selected_ch_num"] == 6
    assert st.session_state["active_draft_id"] == ""
    assert "tray_pages" not in st.session_state


def test_init_navigation_ignores_invalid_chapter_and_auth_ok():
    st.session_state.clear()
    st.query_params.clear()
    st.query_params["ch"] = "999"
    st.query_params["auth"] = "ok"
    chapters_map = {5: {"chapter_num": 5, "title": "Test", "sections": []}}
    state.init_navigation_and_query_params(chapters_map, [5])
    assert st.session_state["selected_ch_num"] == 5
    assert st.session_state.get("authenticated", False) is False


def test_strategy_gallery_category_filters_and_thumbnail_keys():
    from src.strategy_thumbnails import ALL_STRATEGY_TILES
    from src.ui.components import (
        STRATEGY_CATEGORY_FILTER_OPTIONS,
        TILE_CAT_TO_STRATEGY_TYPE,
        filter_strategy_tiles_by_category,
    )

    for tile in ALL_STRATEGY_TILES:
        assert tile.get("thumbnail_svg"), f"Tile {tile.get('code')} missing thumbnail_svg"
        assert tile["category"] in TILE_CAT_TO_STRATEGY_TYPE, (
            f"Tile category '{tile['category']}' missing from TILE_CAT_TO_STRATEGY_TYPE"
        )

    for opt in STRATEGY_CATEGORY_FILTER_OPTIONS:
        filtered = filter_strategy_tiles_by_category(opt)
        assert len(filtered) > 0, f"Category filter '{opt}' returned zero strategy tiles"
