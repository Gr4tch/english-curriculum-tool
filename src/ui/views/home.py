"""Home Gateway view."""

from __future__ import annotations

from typing import Any, Dict, List

import streamlit as st

from src.exporters.gdrive_client import ROOT_FOLDER_NAME
from src.ui.components import (
    render_clean_html,
    render_language_radio,
    render_logout_button,
)
from src.ui.state import reset_chapter_state


def render_home_view(
    chapters_map: Dict[int, Dict[str, Any]],
    sorted_chapter_nums: List[int],
    selected_ch_num: int,
    ch_info: Dict[str, Any],
    ch_sections: List[Dict[str, Any]],
    display_unit: str,
    eq_text: str,
) -> None:
    """Renders the Home Gateway screen with chapter selector, contextual banner, and 2 pathway cards."""
    top_col1, tc_pill, tc_lang, tc_out = st.columns([2.20, 1.30, 1.50, 0.85])

    with top_col1:
        cur_ch = st.session_state["selected_ch_num"]
        cur_ch_idx = sorted_chapter_nums.index(cur_ch) if cur_ch in sorted_chapter_nums else 0

        def on_ch_change() -> None:
            val = st.session_state.get("top_ch_select")
            if val is not None and val in chapters_map:
                reset_chapter_state(val)

        st.selectbox(
            "Current Textbook Chapter:",
            options=sorted_chapter_nums,
            index=cur_ch_idx,
            format_func=lambda n: (
                f"Chapter {n:02d}: Declaration of Independence (Primary Source Document)"
                if (n == 18 or "Declaration" in chapters_map[n]["chapter_title"])
                else f"Chapter {n:02d}: {chapters_map[n]['chapter_title']} ({len(chapters_map[n]['sections'])} spreads)"
            ),
            key="top_ch_select",
            on_change=on_ch_change,
            label_visibility="collapsed",
        )

    with tc_pill:
        top_pill_label = (
            "<b>Primary Source:</b> Declaration of Independence (32 ¶)"
            if "Primary Source" in ch_info["chapter_title"]
            else f"<b>Chapter {selected_ch_num:02d}:</b> {len(ch_sections)} Sections"
        )
        render_clean_html(
            f"""
            <div style="display: flex; align-items: center; justify-content: center; height: 38px; overflow: hidden;">
                <span class="badge-pill" style="font-size: 0.85rem; padding: 0.32rem 0.75rem; margin-right: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; box-sizing: border-box;">
                    {top_pill_label}
                </span>
            </div>
            """
        )

    with tc_lang:
        render_clean_html("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Worksheet Language</div>")
        render_language_radio("Worksheet Language", key="home_lang_toggle", label_visibility="collapsed")

    with tc_out:
        render_logout_button("top_logout_btn")

    render_clean_html(
        '<div style="background: #f8fafc; border: 1px solid #e2e8f0; border-left: 5px solid #1e3a8a; border-radius: 8px; padding: 0.85rem 1.15rem; margin-bottom: 1.0rem; display: grid; grid-template-columns: 1fr auto 2fr auto 1fr; align-items: center; gap: 1.25rem;">'
        '<div style="text-align: left;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Curriculum Unit</div>'
        f'<div style="font-size: 0.95rem; font-weight: 600; color: #0f172a; line-height: 1.35;">{display_unit}</div>'
        "</div>"
        '<div style="width: 1.5px; height: 38px; background: #cbd5e1;"></div>'
        '<div style="text-align: center; padding: 0 0.5rem;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Essential Question</div>'
        f'<div style="font-size: 0.88rem; font-style: italic; color: #1e293b; line-height: 1.4;">"{eq_text}"</div>'
        "</div>"
        '<div style="width: 1.5px; height: 38px; background: #cbd5e1;"></div>'
        '<div style="text-align: right;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Google Drive Folder</div>'
        f'<div style="font-size: 0.82rem; background: #e2e8f0; padding: 0.35rem 0.75rem; border-radius: 6px; color: #0f172a; font-family: monospace; font-weight: 600; white-space: nowrap; display: inline-block;">{ROOT_FOLDER_NAME}</div>'
        "</div></div>"
    )

    render_clean_html(
        """
        <div style="text-align: center; margin-top: 0.5rem; margin-bottom: 2.0rem;">
            <div style="font-size: 2.25rem; font-weight: 800; color: #0f172a; letter-spacing: -0.025em; line-height: 1.15; margin: 0 0 0.25rem 0;">
                Curriculum Design Studio
            </div>
            <div style="font-size: 1.22rem; font-weight: 600; color: #2563eb; font-style: italic; margin: 0 0 0.65rem 0;">
                What would you like to create today?
            </div>
            <div style="width: 44px; height: 3px; background: #93c5fd; border-radius: 2px; margin: 0 auto 0.65rem auto;"></div>
            <div style="font-size: 0.92rem; color: #64748b; font-weight: 400; letter-spacing: 0.01em;">
                Select one of the options below to get started!
            </div>
        </div>
        """
    )

    h_col1, h_col2 = st.columns(2)
    with h_col1:
        render_clean_html(
            """
            <div class="hero-card hero-blue">
                <span class="hero-title" style="color: #1d4ed8;">Packet Builder</span>
                <span class="hero-desc">
                    Customize 2-page, 3-page, or chapter packets, page-by-page. Then export them as PDFs!
                </span>
            </div>
            """
        )
        if st.button("Packet Builder", use_container_width=True, key="btn_hero_packet"):
            st.session_state["nav_view"] = "packet"
            st.rerun()

    with h_col2:
        render_clean_html(
            """
            <div class="hero-card hero-indigo">
                <span class="hero-title" style="color: #4338ca;">Worksheet Gallery</span>
                <span class="hero-desc">
                    Explore the full run of available strategies, and print individual student handouts!
                </span>
            </div>
            """
        )
        if st.button("Worksheet Gallery", use_container_width=True, key="btn_hero_gallery"):
            st.session_state["nav_view"] = "gallery"
            st.session_state["gal_active_tile_code"] = None
            st.rerun()
