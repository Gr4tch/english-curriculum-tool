"""Step 4: Packet Review, Page-by-Page Inspector & Lazy PDF/Drive Export view."""

from __future__ import annotations

from typing import Any, Dict

import streamlit as st

from src.exporters.gdrive_client import (
    get_gdrive_service,
    get_target_section_folder,
)
from src.exporters.pdf_exporter import (
    get_target_custom_units_folder,
    get_target_multi_section_folder,
    upload_packet_bundle_to_google_drive,
)
from src.packet_builder import build_custom_modular_packet, get_page_blocks
from src.preview_renderer import format_booklet_for_web
from src.ui.components import (
    render_clean_html,
    render_context_popover,
    render_language_radio,
    render_lazy_pdf_export_bar,
    render_logout_button,
)
from src.ui.draft_controls import render_export_draft_save_bar


def render_packet_export_view(
    selected_ch_num: int,
    display_unit: str,
    eq_text: str,
) -> None:
    """Renders Step 4: Instant HTML Inspector + On-Demand PDF & Google Drive Export."""
    if not st.session_state.get("tray_pages"):
        st.warning("No pages found in your packet. Returning to Packet Editor...")
        st.session_state["nav_view"] = "packet"
        st.rerun()

    tray_pages = st.session_state["tray_pages"]

    b_col1, b_col2, b_col_lang, b_col3, b_col4 = st.columns([1.15, 2.05, 1.40, 0.72, 0.72])
    with b_col1:
        if st.button("<- Back to Packet Editor", use_container_width=True, key="btn_back_packet_export"):
            st.session_state["nav_view"] = "packet"
            st.rerun()
    with b_col2:
        render_clean_html(
            f"""
            <div style="display: flex; align-items: center; min-height: 38px; overflow: hidden;">
                <span class="badge-pill" style="font-size: 0.82rem; padding: 0.28rem 0.65rem; margin-right: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; box-sizing: border-box;">
                    <b>Step 4:</b> Inspect & Export Packet &bull; Chapter {selected_ch_num:02d} ({len(tray_pages)} Content Pages)
                </span>
            </div>
            """
        )
    with b_col_lang:
        render_clean_html("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Worksheet Language</div>")
        render_language_radio("Worksheet Language", key="export_lang_toggle", label_visibility="collapsed")
    with b_col3:
        render_context_popover(display_unit, eq_text)
    with b_col4:
        render_logout_button("packet_export_logout_btn")

    include_cov = bool(st.session_state.get("pkt_include_cover", False))
    cov_mode = st.session_state.get("pkt_cover_style", "central_idea_tracker")
    foot_mode = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")
    cur_lang = st.session_state.get("handout_language", "en")

    pkt_sig = [
        (
            p.get("page_mode", "standalone"),
            p.get("spread_side", "left"),
            tuple(
                (
                    b.get("section_meta", {}).get("chapter_num"),
                    b.get("section_meta", {}).get("section_code"),
                    b.get("strategy_code"),
                    bool(b.get("is_scaffolded", False)),
                    b.get("cloze_density", "standard"),
                    tuple(b.get("selected_paragraphs") or []),
                )
                for b in get_page_blocks(p)
            ),
        )
        for p in tray_pages
    ]
    pkt_cache_key = f"{pkt_sig}_{include_cov}_{cov_mode}_{foot_mode}_{cur_lang}"
    if "cached_modular_result" not in st.session_state or st.session_state.get("cached_pkt_key") != pkt_cache_key:
        with st.spinner("Assembling modular packet pages..."):
            modular_result = build_custom_modular_packet(
                pages_config=tray_pages,
                include_cover=include_cov,
                cover_mode=cov_mode,
                footer_mode=foot_mode,
                lang=cur_lang,
            )
            st.session_state["cached_modular_result"] = modular_result
            st.session_state["cached_pkt_key"] = pkt_cache_key
    else:
        modular_result = st.session_state["cached_modular_result"]

    base_name = modular_result["base_filename"]
    student_pages_md = modular_result.get("student_pages_md", [])
    teacher_pages_md = modular_result.get("teacher_pages_md", [])
    page_summaries = modular_result.get("page_summaries", [])
    has_cover = modular_result.get("has_cover", False)

    render_clean_html("<div style='height: 12px;'></div>")
    st.markdown("#### Step 4: Inspect, Print & Google Drive Export")

    def _upload_packet_to_drive(s_pdf: bytes, t_pdf: bytes) -> Dict[str, Any]:
        drive_service = get_gdrive_service()
        is_single = modular_result["is_single_section"]
        p_ch_num = modular_result["primary_chapter_num"]
        p_ch_title = modular_result["primary_chapter_title"]
        p_sec_code = modular_result["primary_section_code"]
        p_sec_title = modular_result["primary_section_title"]

        all_tray_ch_nums = {
            b.get("section_meta", {}).get("chapter_num")
            for p in tray_pages
            for b in get_page_blocks(p)
        }
        if is_single:
            target_f_id, target_f_path, _ = get_target_section_folder(
                drive_service,
                chapter_num=p_ch_num,
                chapter_title=p_ch_title,
                section_code=p_sec_code,
                section_title=p_sec_title,
            )
        elif len(all_tray_ch_nums) == 1:
            target_f_id, target_f_path, _ = get_target_multi_section_folder(
                drive_service,
                chapter_num=p_ch_num,
                chapter_title=p_ch_title,
            )
        else:
            target_f_id, target_f_path, _ = get_target_custom_units_folder(drive_service)

        res = upload_packet_bundle_to_google_drive(
            service=drive_service,
            student_pdf_bytes=s_pdf,
            student_filename=f"{base_name}_Student.pdf",
            teacher_pdf_bytes=t_pdf,
            teacher_filename=f"{base_name}_Teacher_Answer_Key.pdf",
            parent_folder_id=target_f_id,
            folder_path_display=target_f_path,
        )
        return {
            "folder_path": target_f_path,
            "student_link": res["student"]["link"],
            "teacher_link": res["teacher"]["link"],
        }

    render_lazy_pdf_export_bar(
        state_key="pkt_compiled_pdfs",
        student_html=modular_result["student_packet_html"],
        teacher_html=modular_result["teacher_key_html"],
        student_title=f"{base_name} - Student Packet",
        teacher_title=f"{base_name} - Teacher Answer Key",
        student_filename=f"{base_name}_Student.pdf",
        teacher_filename=f"{base_name}_Teacher_Key.pdf",
        bundle_filename=f"{base_name}_Complete_Bundle.zip",
        drive_upload_fn=_upload_packet_to_drive,
        drive_button_key="btn_gdrive_packet",
    )

    render_export_draft_save_bar(
        selected_ch_num=selected_ch_num,
        tray_pages=tray_pages,
        base_name=base_name,
        cur_lang=cur_lang,
        include_cov=include_cov,
        cov_mode=cov_mode,
        foot_mode=foot_mode,
    )

    render_clean_html("<div style='height: 14px;'></div>")
    insp_pages_count = len(student_pages_md)
    raw_prev_idx = st.session_state.get("export_preview_idx", 0)
    if not isinstance(raw_prev_idx, int) or raw_prev_idx < 0:
        raw_prev_idx = 0
    preview_idx = min(raw_prev_idx, max(0, insp_pages_count - 1))
    st.session_state["export_preview_idx"] = preview_idx

    with st.expander(f"Complete Packet Page-by-Page Inspector ({insp_pages_count} Pages)", expanded=True):
        insp_tile_meta = []
        for i in range(insp_pages_count):
            if i < len(page_summaries):
                ps = page_summaries[i]
                insp_tile_meta.append((ps.get("title", f"Page {i + 1}"), ps.get("subtitle", "")))
            elif has_cover and i == 0:
                insp_tile_meta.append(("Cover Page", "Packet Cover"))
            else:
                insp_tile_meta.append((f"Page {i + 1}", "Handout Page"))

        insp_nav_c1, insp_nav_c2, insp_nav_c3 = st.columns([1.0, 3.2, 1.0])
        with insp_nav_c1:
            if st.button("<- Previous", key="btn_prev_page", disabled=(preview_idx == 0), use_container_width=True):
                st.session_state["export_preview_idx"] = preview_idx - 1
                st.rerun()
        with insp_nav_c2:
            def on_insp_jump_change() -> None:
                val = st.session_state.get("insp_page_jump_select")
                if isinstance(val, int) and 0 <= val < insp_pages_count:
                    st.session_state["export_preview_idx"] = val

            st.session_state["insp_page_jump_select"] = preview_idx
            st.selectbox(
                "Jump to Page:",
                options=list(range(insp_pages_count)),
                format_func=lambda idx: f"{insp_tile_meta[idx][0]} — {insp_tile_meta[idx][1]} ({idx + 1}/{insp_pages_count})",
                key="insp_page_jump_select",
                on_change=on_insp_jump_change,
                label_visibility="collapsed",
            )
        with insp_nav_c3:
            if st.button("Next ->", key="btn_next_page", disabled=(preview_idx == insp_pages_count - 1), use_container_width=True):
                st.session_state["export_preview_idx"] = preview_idx + 1
                st.rerun()

        tile_cols = st.columns(insp_pages_count)
        for i in range(insp_pages_count):
            with tile_cols[i]:
                is_active = (i == preview_idx)
                active_cls = "inspector-tile-active" if is_active else "inspector-tile-inactive"
                tile_title, tile_sub = insp_tile_meta[i]
                render_clean_html(
                    f"""
                    <div class="inspector-tile {active_cls}">
                        <div style="font-size: 0.78rem; font-weight: 700; color: {'#1e3a8a' if is_active else '#0f172a'}; width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                            {tile_title}
                        </div>
                        <div style="font-size: 0.70rem; color: #475569; width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px;">
                            {tile_sub}
                        </div>
                        <div style="font-size: 0.65rem; color: {'#2563eb' if is_active else '#94a3b8'}; font-weight: 600; margin-top: 3px; white-space: nowrap;">
                            {'Viewing' if is_active else 'Click to View'}
                        </div>
                    </div>
                    """
                )
                if st.button(f"View Page {i + 1}", key=f"btn_insp_page_{i}", use_container_width=True):
                    st.session_state["export_preview_idx"] = i
                    st.rerun()

        render_clean_html("<div style='height: 10px;'></div>")
        std_page_md = student_pages_md[preview_idx] if preview_idx < len(student_pages_md) else ""
        tch_page_md = teacher_pages_md[preview_idx] if preview_idx < len(teacher_pages_md) else ""
        std_page_html = format_booklet_for_web(std_page_md)
        tch_page_html = format_booklet_for_web(tch_page_md)

        if has_cover and preview_idx == 0:
            tab_title_std = "Student Cover Page"
            tab_title_tch = "Teacher Packet Cover"
        else:
            ps_cur = page_summaries[preview_idx] if preview_idx < len(page_summaries) else {}
            edition_lbl = "Includes Scaffolded" if ps_cur.get("is_scaffolded") else "Standard Edition"
            tab_title_std = f"Student Handout ({edition_lbl})"
            tab_title_tch = "Teacher Answer Key & Exemplar"

        preview_tab1, preview_tab2 = st.tabs([tab_title_std, tab_title_tch])
        with preview_tab1:
            render_clean_html(std_page_html)
        with preview_tab2:
            render_clean_html(tch_page_html)
