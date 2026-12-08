"""Centralized Streamlit session-state initialization, query-param validation, and chapter resets."""

from __future__ import annotations

from typing import Any, Dict, List

import streamlit as st

LANG_WIDGET_KEYS = (
    "home_lang_toggle",
    "packet_lang_toggle",
    "export_lang_toggle",
    "gal_lang_toggle",
)


def init_navigation_and_query_params(
    chapters_map: Dict[int, Dict[str, Any]],
    sorted_chapter_nums: List[int],
) -> None:
    """Initializes navigation state and safely applies initial URL query parameters."""
    if "nav_view" not in st.session_state:
        st.session_state["nav_view"] = "home"
    if "selected_ch_num" not in st.session_state:
        st.session_state["selected_ch_num"] = 5 if 5 in sorted_chapter_nums else sorted_chapter_nums[0]
    if "handout_language" not in st.session_state:
        st.session_state["handout_language"] = "en"

    if "query_params_initialized" not in st.session_state:
        st.session_state["query_params_initialized"] = True

        if "nav" in st.query_params:
            target_nav = str(st.query_params["nav"]).strip().lower()
            if target_nav in ("packet", "packet_export", "gallery", "home"):
                st.session_state["nav_view"] = target_nav

        if "lang" in st.query_params:
            target_lang = str(st.query_params["lang"]).strip().lower()
            if target_lang in ("en", "es"):
                st.session_state["handout_language"] = target_lang

        if "strategy" in st.query_params:
            strat = str(st.query_params["strategy"]).strip()
            if strat:
                st.session_state["gal_active_tile_code"] = strat

        if "ch" in st.query_params:
            try:
                cand_ch = int(st.query_params["ch"])
                if cand_ch in chapters_map:
                    st.session_state["selected_ch_num"] = cand_ch
            except Exception:
                pass


def clear_editor_widget_states() -> None:
    """Clears per-block editor widget keys and cached packet results."""
    for k in list(st.session_state.keys()):
        if k.startswith("ed_page_") or k.startswith("ed_blk_"):
            st.session_state.pop(k, None)
    st.session_state.pop("cached_modular_result", None)
    st.session_state.pop("cached_pkt_key", None)
    st.session_state.pop("pkt_compiled_pdfs", None)


def reset_chapter_state(new_ch_num: int) -> None:
    """Resets chapter-scoped Packet Builder & draft identity state when switching chapters."""
    st.session_state["selected_ch_num"] = new_ch_num
    st.session_state["active_draft_id"] = ""
    st.session_state["active_draft_name"] = ""
    st.session_state["active_draft_saved_at"] = ""
    st.session_state["pkt_draft_name_input"] = ""
    st.session_state["pkt_export_draft_name_input"] = ""
    st.session_state.pop("tray_pages", None)
    st.session_state.pop("tray_chapter_num", None)
    st.session_state.pop("pending_scope_overwrite", None)
    st.session_state.pop("pending_ch_switch", None)
    st.session_state.pop("last_merge_undo", None)
    st.session_state.pop("tray_merge_notice", None)
    clear_editor_widget_states()


def apply_pending_draft_sync() -> None:
    """Applies deferred widget synchronization before any screen widgets mount."""
    if st.session_state.pop("_pending_draft_sync", False):
        st.session_state["packet_scope_radio"] = st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)")
        st.session_state["include_cover_toggle"] = bool(st.session_state.get("pkt_include_cover", False))
        st.session_state["cover_style_select"] = st.session_state.get("pkt_cover_style", "central_idea_tracker")
        st.session_state["footer_style_select"] = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")
        st.session_state["pkt_draft_name_input"] = st.session_state.get("active_draft_name", "")
        st.session_state["pkt_export_draft_name_input"] = st.session_state.get("active_draft_name", "")
        expected_lang_lbl = "Español" if st.session_state.get("handout_language") == "es" else "English"
        for lk in LANG_WIDGET_KEYS:
            st.session_state[lk] = expected_lang_lbl
    elif "_pending_draft_name_sync" in st.session_state:
        new_dn = st.session_state.pop("_pending_draft_name_sync")
        st.session_state["pkt_draft_name_input"] = new_dn
        st.session_state["pkt_export_draft_name_input"] = new_dn
