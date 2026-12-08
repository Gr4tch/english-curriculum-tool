"""Reusable UI components: clean HTML renderer, navbar, strategy gallery, modal, and lazy PDF/Drive bar."""

from __future__ import annotations

import logging
import re
from typing import Any, Callable, Dict, List, Optional

import streamlit as st

from src.exporters.gdrive_client import DriveAuthError, ROOT_FOLDER_NAME
from src.exporters.pdf_exporter import create_pdf_bundle_zip
from src.preview_renderer import format_booklet_for_web
from src.strategy_thumbnails import ALL_STRATEGY_TILES
from src.ui.auth import perform_logout
from src.ui.data import compile_both_pdfs_cached
from src.ui.state import LANG_WIDGET_KEYS

logger = logging.getLogger(__name__)

TILE_CAT_TO_STRATEGY_TYPE = {
    "Central Idea": "central_idea",
    "Anti-Copycat": "anti_copycat",
    "Active Reading": "reading_organizer",
    "Reading Organizer": "reading_organizer",
    "The Writing Revolution": "twr",
    "Writing (TWR)": "twr",
    "Critical Thinking": "critical_thinking",
    "Vocabulary": "vocab",
    "Assessment": "assessment",
}

STRATEGY_CATEGORY_FILTER_OPTIONS = [
    f"All Strategies ({len(ALL_STRATEGY_TILES)})",
    "Central Idea & Anti-Copycat",
    "Reading Organizers & CLOZE",
    "Critical Thinking & DOK",
    "Writing (TWR)",
    "Vocab & Assessment",
]


def render_clean_html(html_str: str) -> None:
    """
    Safely renders HTML in Streamlit by collapsing inter-tag newlines and leading indentation.
    Guarantees CommonMark never coerces indented HTML into <pre><code> blocks (RULES.md §3.2).
    """
    clean = re.sub(r">\s*\n\s*<", "><", html_str.strip())
    clean = re.sub(r"\n\s*", " ", clean)
    st.markdown(clean, unsafe_allow_html=True)


def filter_strategy_tiles_by_category(cat_choice: str) -> List[Dict[str, Any]]:
    if "Central Idea" in cat_choice:
        return [t for t in ALL_STRATEGY_TILES if t["category"] in ("Central Idea", "Anti-Copycat")]
    if "Reading" in cat_choice:
        return [t for t in ALL_STRATEGY_TILES if t["category"] in ("Active Reading", "Reading Organizer")]
    if "Critical Thinking" in cat_choice:
        return [t for t in ALL_STRATEGY_TILES if t["category"] == "Critical Thinking"]
    if "Writing" in cat_choice:
        return [t for t in ALL_STRATEGY_TILES if t["category"] in ("The Writing Revolution", "Writing (TWR)")]
    if "Vocab" in cat_choice:
        return [t for t in ALL_STRATEGY_TILES if t["category"] in ("Vocabulary", "Assessment")]
    return ALL_STRATEGY_TILES


def render_language_radio(label: str, key: str, label_visibility: str = "collapsed") -> str:
    """Renders an English / Español worksheet language radio synchronized across views."""
    cur_lang = st.session_state.get("handout_language", "en")
    target_val = "Español" if cur_lang == "es" else "English"
    if st.session_state.get(key) not in ("English", "Español"):
        st.session_state[key] = target_val

    def _on_lang_change() -> None:
        chosen = st.session_state.get(key, "English")
        new_code = "es" if chosen == "Español" else "en"
        if st.session_state.get("handout_language") != new_code:
            st.session_state["handout_language"] = new_code
            st.session_state.pop("cached_modular_result", None)
            st.session_state.pop("cached_pkt_key", None)
            st.session_state.pop("pkt_compiled_pdfs", None)
        for k in LANG_WIDGET_KEYS:
            if k != key:
                st.session_state[k] = chosen

    chosen_lbl = st.radio(
        label,
        options=["English", "Español"],
        horizontal=True,
        key=key,
        on_change=_on_lang_change,
        label_visibility=label_visibility,
    )
    return "es" if chosen_lbl == "Español" else "en"


def render_context_popover(
    display_unit: str,
    eq_text: str,
    extra_caption: str = "",
) -> None:
    """Renders the standard Context popover with Curriculum Unit, Essential Question, and Drive folder."""
    with st.popover("Context", use_container_width=True):
        st.markdown(f"**Curriculum Unit:** {display_unit}")
        st.markdown(f"**Essential Question:** *\"{eq_text}\"*")
        st.markdown(f"**Google Drive Folder:** `{ROOT_FOLDER_NAME}`")
        if extra_caption:
            st.caption(extra_caption)


def render_logout_button(key: str) -> None:
    if st.button("Log Out", key=key, use_container_width=True):
        perform_logout()


def render_strategy_card_grid(
    tiles_list: List[Dict[str, Any]],
    active_code: Optional[str],
    key_prefix: str,
) -> Optional[str]:
    """Renders a 3-column interactive card grid with full-card invisible click overlays."""
    clicked_code: Optional[str] = None
    grid_cols_per_row = 3
    for row_start in range(0, len(tiles_list), grid_cols_per_row):
        row_tiles = tiles_list[row_start : row_start + grid_cols_per_row]
        cols = st.columns(grid_cols_per_row)
        for col_idx, tile in enumerate(row_tiles):
            with cols[col_idx]:
                is_sel = (active_code == tile["code"])
                border_style = (
                    "border: 2.5px solid #1e3a8a; background: #f0f7ff;"
                    if is_sel
                    else "border: 1.5px solid #cbd5e1; background: #ffffff;"
                )
                sel_badge_html = (
                    '<span style="font-size: 0.72rem; font-weight: 700; color: #1e3a8a;">Active</span>'
                    if is_sel
                    else ""
                )
                raw_thumb = tile.get("thumbnail_svg", "")
                clean_thumb = re.sub(r">\s*\n\s*<", "><", re.sub(r"\n\s*", " ", raw_thumb.strip()))
                subtitle = tile.get("subtitle", "")
                card_html = (
                    f'<div class="strategy-tile-card{" strategy-tile-active" if is_sel else ""}" '
                    f'style="{border_style} border-radius: 10px; padding: 0.75rem; margin-bottom: 0.85rem; min-height: 255px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">'
                    f'<div>'
                    f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">'
                    f'<span class="badge-pill" style="font-size: 0.72rem; padding: 0.15rem 0.5rem;">{tile["category"]}</span>'
                    f"{sel_badge_html}"
                    f"</div>"
                    f'<div style="font-size: 0.95rem; font-weight: 700; color: #0f172a; margin-bottom: 0.2rem;">{tile["name"]}</div>'
                    f'<div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.5rem;">{subtitle}</div>'
                    f'<div style="margin-bottom: 0.5rem;">{clean_thumb}</div>'
                    f"</div>"
                    f'<div style="font-size: 0.76rem; color: #334155; margin-top: 0.35rem; line-height: 1.35;"><b>Target:</b> {tile["best_for"]}</div>'
                    f"</div>"
                )
                render_clean_html(card_html)
                btn_acc_label = f"{tile['name']} - Active" if is_sel else f"Select {tile['name']}"
                if st.button(
                    btn_acc_label,
                    key=f"btn_tile_{key_prefix}_{tile['code']}",
                    use_container_width=True,
                ):
                    clicked_code = tile["code"]
    return clicked_code


def render_packet_strategy_gallery(
    tiles_list: List[Dict[str, Any]],
    active_code: Optional[str],
    key_prefix: str,
    on_select_fn: Optional[Callable[[str, str], None]] = None,
) -> Optional[str]:
    """Renders a compact 4-column visual strategy gallery for the Packet Builder block editor."""
    clicked_code: Optional[str] = None
    cols_per_row = 4
    for row_start in range(0, len(tiles_list), cols_per_row):
        row_tiles = tiles_list[row_start : row_start + cols_per_row]
        cols = st.columns(cols_per_row)
        for col_idx, tile in enumerate(row_tiles):
            with cols[col_idx]:
                is_sel = (active_code == tile["code"])
                border_style = (
                    "border: 2.5px solid #1e3a8a; background: #eff6ff; box-shadow: 0 4px 12px rgba(30, 58, 138, 0.14);"
                    if is_sel
                    else "border: 1.5px solid #cbd5e1; background: #ffffff; box-shadow: 0 1px 2px rgba(0,0,0,0.04);"
                )
                sel_badge_html = (
                    '<span style="font-size: 0.66rem; font-weight: 700; color: #ffffff; background: #1e3a8a; padding: 1px 7px; border-radius: 999px; white-space: nowrap;">Active</span>'
                    if is_sel
                    else ""
                )
                raw_thumb = tile.get("thumbnail_svg", "")
                clean_thumb = re.sub(r">\s*\n\s*<", "><", re.sub(r"\n\s*", " ", raw_thumb.strip()))
                card_html = (
                    f'<div class="strategy-tile-card{" strategy-tile-active" if is_sel else ""}" '
                    f'style="{border_style} border-radius: 9px; padding: 0.55rem 0.6rem; margin-bottom: 0.6rem; min-height: 158px; display: flex; flex-direction: column; justify-content: space-between; box-sizing: border-box;">'
                    f"<div>"
                    f'<div style="display: flex; justify-content: space-between; align-items: center; gap: 0.25rem; margin-bottom: 0.3rem;">'
                    f'<span class="badge-pill" style="font-size: 0.66rem; padding: 0.1rem 0.42rem; margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 125px;">{tile["category"]}</span>'
                    f"{sel_badge_html}"
                    f"</div>"
                    f'<div style="font-size: 0.84rem; font-weight: 700; color: {"#1e3a8a" if is_sel else "#0f172a"}; margin-bottom: 0.35rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{tile["name"]}</div>'
                    f"</div>"
                    f'<div class="pkt-tile-thumb">{clean_thumb}</div>'
                    f"</div>"
                )
                render_clean_html(card_html)
                btn_acc_label = f"{tile['name']} - Selected" if is_sel else f"Select {tile['name']}"
                if st.button(
                    btn_acc_label,
                    key=f"btn_tile_{key_prefix}_{tile['code']}",
                    use_container_width=True,
                ):
                    strat_type = TILE_CAT_TO_STRATEGY_TYPE.get(tile["category"], "central_idea")
                    if on_select_fn is not None:
                        on_select_fn(tile["code"], strat_type)
                    clicked_code = tile["code"]
                    st.rerun()
    return clicked_code


@st.dialog("Page Live Preview", width="large")
def show_page_preview_modal(
    page_cfg: Dict[str, Any],
    page_num: int,
    footer_mode: str,
    build_packed_page_fn: Callable[..., Dict[str, Any]],
    get_page_blocks_fn: Callable[[Dict[str, Any]], List[Dict[str, Any]]],
) -> None:
    """Opens a full-width modal displaying both Student Handout and Teacher Answer Key."""
    lang_cur = st.session_state.get("handout_language", "en")
    rendered = build_packed_page_fn(page_cfg=page_cfg, footer_mode=footer_mode, lang=lang_cur)
    blks = get_page_blocks_fn(page_cfg)
    any_scaf = any(bool(b.get("is_scaffolded", False)) for b in blks)
    ed_badge = (
        '<span class="badge-pill badge-scaf" style="font-size: 0.72rem;">Includes Scaffolded</span>'
        if any_scaf else
        '<span class="badge-pill badge-gray" style="font-size: 0.72rem;">Standard Edition</span>'
    )
    side = page_cfg.get("spread_side", "")
    side_lbl = " (Left Page)" if (page_cfg.get("page_mode") == "packed" and side == "left") else (
        " (Right Page)" if (page_cfg.get("page_mode") == "packed" and side == "right") else ""
    )

    m_hdr1, m_hdr2 = st.columns([3.0, 1.35])
    with m_hdr1:
        render_clean_html(
            f"""
            <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.4rem;">
                <span class="badge-pill" style="font-size: 0.85rem; padding: 0.22rem 0.65rem; background: #dbeafe; color: #1e3a8a;">Page {page_num}: {rendered['page_title']}{side_lbl}</span>
                <span style="font-size: 0.96rem; font-weight: 700; color: #0f172a;">{rendered['page_subtitle']}</span>
                {ed_badge}
            </div>
            """
        )
    with m_hdr2:
        render_language_radio("Worksheet Language", key=f"modal_lang_toggle_{page_num}", label_visibility="collapsed")

    std_html = format_booklet_for_web(rendered["student_md"])
    ex_html = format_booklet_for_web(rendered["teacher_md"])

    tab_std, tab_ex = st.tabs(["Student Handout Preview", "Teacher Answer Key & Exemplar"])
    with tab_std:
        render_clean_html(std_html)
    with tab_ex:
        render_clean_html(ex_html)


def render_lazy_pdf_export_bar(
    state_key: str,
    student_html: str,
    teacher_html: str,
    student_title: str,
    teacher_title: str,
    student_filename: str,
    teacher_filename: str,
    bundle_filename: str,
    drive_upload_fn: Callable[[bytes, bytes], Dict[str, Any]],
    drive_button_key: str,
    compile_button_label: str = "Compile Print-Ready PDFs",
) -> None:
    """
    Lazy on-demand PDF compilation + download + Google Drive upload bar.
    Prevents Playwright Chromium from blocking preview browsing until the teacher exports.
    """
    content_sig = f"{hash(student_html)}_{hash(teacher_html)}_{student_filename}"
    cached = st.session_state.get(state_key)
    has_compiled = isinstance(cached, dict) and cached.get("sig") == content_sig and bool(cached.get("student_pdf"))

    if not has_compiled:
        c_btn, c_info = st.columns([1.4, 2.6])
        with c_btn:
            compile_clicked = st.button(
                compile_button_label,
                key=f"btn_compile_{state_key}",
                type="primary",
                use_container_width=True,
            )
        with c_info:
            st.caption("Previews below are live. Click to generate Letter-size print PDFs, ZIP bundle, or save to Google Drive.")

        if compile_clicked:
            with st.spinner("Compiling Letter-size vector PDFs via Chromium..."):
                try:
                    s_pdf, t_pdf = compile_both_pdfs_cached(
                        student_html, student_title, teacher_html, teacher_title
                    )
                    z_bytes = create_pdf_bundle_zip({
                        student_filename: s_pdf,
                        teacher_filename: t_pdf,
                    })
                    st.session_state[state_key] = {
                        "sig": content_sig,
                        "student_pdf": s_pdf,
                        "teacher_pdf": t_pdf,
                        "bundle_zip": z_bytes,
                    }
                    st.rerun()
                except Exception as pdf_err:
                    logger.error(f"PDF compilation failed: {pdf_err}", exc_info=True)
                    st.error(
                        f"PDF compilation failed: {pdf_err}. "
                        "You can retry compilation or print the preview directly using Ctrl+P / Cmd+P."
                    )
        return

    s_pdf = cached["student_pdf"]
    t_pdf = cached["teacher_pdf"]
    z_bytes = cached["bundle_zip"]

    dl_c1, dl_c2, dl_c3, dl_c4 = st.columns([1.45, 1.25, 1.25, 1.55])
    with dl_c1:
        st.download_button(
            "Download Complete Bundle (.zip)",
            data=z_bytes,
            file_name=bundle_filename,
            mime="application/zip",
            type="primary",
            use_container_width=True,
        )
    with dl_c2:
        st.download_button(
            "Download Student PDF",
            data=s_pdf,
            file_name=student_filename,
            mime="application/pdf",
            use_container_width=True,
        )
    with dl_c3:
        st.download_button(
            "Download Teacher Key PDF",
            data=t_pdf,
            file_name=teacher_filename,
            mime="application/pdf",
            use_container_width=True,
        )
    with dl_c4:
        if st.button("Save Both to Google Drive (PDFs)", use_container_width=True, key=drive_button_key):
            with st.spinner("Connecting to Google Drive and uploading PDFs..."):
                try:
                    upload_info = drive_upload_fn(s_pdf, t_pdf)
                    st.success(
                        f"**Saved to Google Drive!**\n\n"
                        f"- Destination Folder: `{upload_info['folder_path']}`\n"
                        f"- Student Packet: [View PDF in Drive]({upload_info['student_link']})\n"
                        f"- Teacher Answer Key (Private): [View PDF in Drive]({upload_info['teacher_link']})"
                    )
                except DriveAuthError as auth_err:
                    st.error(f"Google Drive authentication required: {auth_err}")
                except Exception as ex:
                    logger.error(f"Google Drive upload error: {ex}", exc_info=True)
                    st.error(f"Google Drive synchronization encountered an issue: {ex}")
