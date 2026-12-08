"""Pathway 2: Standalone Strategy Worksheet Gallery view."""

from __future__ import annotations

from typing import Any, Dict, List

import streamlit as st

from src.curriculum.packing import get_major_section_key
from src.exporters.gdrive_client import get_gdrive_service, get_target_section_folder
from src.exporters.pdf_exporter import (
    get_target_multi_section_folder,
    upload_packet_bundle_to_google_drive,
)
from src.packet_builder import (
    build_multi_section_strategy_handout,
    build_standalone_strategy_handout,
)
from src.preview_renderer import format_booklet_for_web, format_half_sheet_2up
from src.strategy_thumbnails import get_tile_by_code
from src.ui.components import (
    STRATEGY_CATEGORY_FILTER_OPTIONS,
    TILE_CAT_TO_STRATEGY_TYPE,
    filter_strategy_tiles_by_category,
    render_clean_html,
    render_context_popover,
    render_language_radio,
    render_lazy_pdf_export_bar,
    render_logout_button,
    render_strategy_card_grid,
)
from src.ui.data import DOI_PARAGRAPH_OPTIONS, load_section_markdown


def render_gallery_view(
    chapters_map: Dict[int, Dict[str, Any]],
    sorted_chapter_nums: List[int],
    selected_ch_num: int,
    display_unit: str,
    eq_text: str,
) -> None:
    """Renders Pathway 2: Standalone Strategy Worksheet Gallery with lazy PDF export and Packet Builder handoff."""
    active_tile_code = st.session_state.get("gal_active_tile_code", None)
    if active_tile_code and not get_tile_by_code(active_tile_code):
        active_tile_code = None
        st.session_state["gal_active_tile_code"] = None

    nav_c1, nav_c2, nav_c3, nav_lang, nav_c4, nav_c5 = st.columns([0.90, 1.55, 1.55, 1.35, 0.72, 0.72])
    with nav_c1:
        if st.button("<- Main Menu", use_container_width=True, key="btn_back_gallery"):
            st.session_state["nav_view"] = "home"
            st.session_state["gal_active_tile_code"] = None
            st.session_state.pop("gal_added_flash", None)
            st.rerun()

    with nav_c2:
        gal_ch_num = st.selectbox(
            "Chapter:",
            options=sorted_chapter_nums,
            index=sorted_chapter_nums.index(selected_ch_num) if selected_ch_num in sorted_chapter_nums else 0,
            format_func=lambda n: f"Ch {n:02d}: Declaration of Independence" if (n == 18 or "Declaration" in chapters_map[n]["chapter_title"]) else f"Ch {n:02d}: {chapters_map[n]['chapter_title']}",
            key="gal_select_ch",
            label_visibility="collapsed",
        )
        if gal_ch_num != st.session_state["selected_ch_num"]:
            st.session_state["selected_ch_num"] = gal_ch_num
            st.rerun()

    gal_ch_sections = chapters_map[gal_ch_num]["sections"]
    with nav_c3:
        if active_tile_code == "ro_02_multi_section_cause_effect":
            avail_secs = gal_ch_sections
            default_codes = [s["section_code"] for s in avail_secs[:2]]
            for s in avail_secs:
                k = f"cb_ms_{gal_ch_num}_{s['section_code']}"
                if k not in st.session_state:
                    st.session_state[k] = (s["section_code"] in default_codes)

            gal_selected_secs = [s for s in avail_secs if st.session_state.get(f"cb_ms_{gal_ch_num}_{s['section_code']}", False)]
            num_checked = len(gal_selected_secs)
            if num_checked == 0 and avail_secs:
                gal_selected_secs = avail_secs[:2]
            gal_selected_sec = gal_selected_secs[0]
            pop_label = f"Sec. {', '.join(str(s['section_code']) for s in gal_selected_secs)}"

            with st.popover(pop_label, use_container_width=True):
                render_clean_html(
                    f"""
                    <div style="font-weight: 700; font-size: 0.92rem; color: #0f172a; margin-bottom: 0.15rem;">
                        Multi-Section Cause &amp; Effect Spreads
                    </div>
                    <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.65rem;">
                        Check 2 or 3 chronological section spreads from Chapter {gal_ch_num:02d} (4–6 rows total):
                    </div>
                    """
                )
                if len(avail_secs) >= 2:
                    render_clean_html("<div style='font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>Quick Presets:</div>")
                    p_c1, p_c2, p_c3 = st.columns(3)
                    with p_c1:
                        if st.button(f"First 2 ({avail_secs[0]['section_code']} + {avail_secs[1]['section_code']})", key=f"btn_p1_{gal_ch_num}", use_container_width=True):
                            for s in avail_secs:
                                st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [avail_secs[0]["section_code"], avail_secs[1]["section_code"]])
                            st.rerun()
                    with p_c2:
                        if len(avail_secs) >= 3 and st.button(f"Next 2 ({avail_secs[1]['section_code']} + {avail_secs[2]['section_code']})", key=f"btn_p2_{gal_ch_num}", use_container_width=True):
                            for s in avail_secs:
                                st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [avail_secs[1]["section_code"], avail_secs[2]["section_code"]])
                            st.rerun()
                    with p_c3:
                        if len(avail_secs) >= 3 and st.button("All 3 Spreads", key=f"btn_p3_{gal_ch_num}", use_container_width=True):
                            for s in avail_secs:
                                st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [x["section_code"] for x in avail_secs[:3]])
                            st.rerun()
                    render_clean_html("<hr style='margin: 0.50rem 0; border: none; border-top: 1px solid #e2e8f0;'/>")

                render_clean_html("<div style='font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>Chapter Sections:</div>")
                for s in avail_secs:
                    s_code = s["section_code"]
                    cb_key = f"cb_ms_{gal_ch_num}_{s_code}"
                    is_cur = st.session_state.get(cb_key, False)
                    st.checkbox(f"Sec. {s_code}: {s['title']} (pp. {s['printed_pages']})", key=cb_key, disabled=(not is_cur and num_checked >= 3))

                if num_checked >= 3:
                    st.caption("Maximum 3 sections selected to maintain a clean single-page handout layout.")
                elif num_checked < 2:
                    st.warning("Please check at least 2 sections for the multi-section cause & effect worksheet.")
        elif gal_ch_num == 18 or str(gal_ch_sections[0].get("section_code", "")).upper() == "DOI":
            gal_selected_sec = gal_ch_sections[0]
            gal_selected_secs = [gal_selected_sec]
            doi_sel_cur = st.session_state.get("doi_selected_paras", [1, 2])
            doi_pop_label = f"¶ DOI ({len(doi_sel_cur)} paras)" if active_tile_code == "read_06_whole_section_cloze" else "Sec. DOI (Primary Source)"
            with st.popover(doi_pop_label, use_container_width=True):
                render_clean_html(
                    """
                    <div style="font-weight: 700; font-size: 0.92rem; color: #0f172a; margin-bottom: 0.15rem;">
                        Declaration of Independence
                    </div>
                    <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.65rem;">
                        Textbook pages R4–R7 (Citizenship Handbook) &bull; 32 authentic paragraphs.
                    </div>
                    """
                )
                if active_tile_code == "read_06_whole_section_cloze":
                    st.caption(f"Currently selected: {len(doi_sel_cur)} paragraphs ({'1-page layout' if len(doi_sel_cur) <= 3 else '2-page spread'}). Configure paragraphs below.")
                else:
                    st.caption("Primary Source Document: The Declaration of Independence.")
        else:
            gal_selected_sec = st.selectbox(
                "Section Spread to Practice:",
                options=gal_ch_sections,
                format_func=lambda s: f"Sec. {s['section_code']}: {s['title']} (pp. {s['printed_pages']})",
                key=f"gal_select_sec_{gal_ch_num}",
                label_visibility="collapsed",
            )
            gal_selected_secs = [gal_selected_sec]

    with nav_lang:
        render_clean_html("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Worksheet Language</div>")
        render_language_radio("Worksheet Language", key="gal_lang_toggle", label_visibility="collapsed")

    with nav_c4:
        cap_txt = (
            "Primary Source Document: The Declaration of Independence (32 Paragraphs)."
            if "Primary Source" in chapters_map[gal_ch_num]["chapter_title"]
            else f"{len(gal_ch_sections)} section spreads in Chapter {gal_ch_num:02d}."
        )
        render_context_popover(display_unit, eq_text, extra_caption=cap_txt)

    with nav_c5:
        render_logout_button("gal_logout_btn")

    gal_sec_code = str(gal_selected_sec["section_code"])
    gal_raw_md = load_section_markdown(gal_selected_sec)

    if not active_tile_code:
        render_clean_html("<div style='font-size: 0.95rem; font-weight: 700; color: #0f172a; margin-bottom: 0.20rem;'>All-in-One Visual Strategy Grid — Choose a Worksheet Layout</div>")
        st.caption("Select any template card below to generate a focused 1-page worksheet and authentic student exemplar grounded in this section:")

        category_filter = st.radio(
            "Filter by Pedagogical Category:",
            options=STRATEGY_CATEGORY_FILTER_OPTIONS,
            horizontal=True,
            key="gal_cat_filter",
            label_visibility="collapsed",
        )
        filtered_tiles = filter_strategy_tiles_by_category(category_filter)
        clicked = render_strategy_card_grid(filtered_tiles, active_code=None, key_prefix="gal_grid")
        if clicked:
            st.session_state["gal_active_tile_code"] = clicked
            st.query_params["strategy"] = clicked
            st.rerun()
        return

    # ── Focused Worksheet Preview & Export ──
    active_tile = get_tile_by_code(active_tile_code)
    active_cat_key = TILE_CAT_TO_STRATEGY_TYPE.get(active_tile["category"], "central_idea")

    tb_c1, tb_c2, tb_c3, tb_c4 = st.columns([2.25, 1.0, 1.15, 1.05])
    with tb_c1:
        t_sub1, t_sub2 = st.columns([3.2, 0.95])
        with t_sub1:
            render_clean_html(
                f"""
                <div class="active-strategy-toolbar">
                    <span style="font-size: 0.84rem; font-weight: 700; color: #166534; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; flex: 1;">{active_tile['name']}</span>
                    <span class="badge-pill" style="font-size: 0.68rem; padding: 0.12rem 0.42rem; background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; margin: 0; white-space: nowrap; flex-shrink: 0;">{active_tile['category']}</span>
                </div>
                """
            )
        with t_sub2:
            if st.button("Change", key="btn_clear_active_tile", use_container_width=True, help="Choose another strategy layout"):
                st.session_state["gal_active_tile_code"] = None
                st.session_state.pop("gal_added_flash", None)
                try:
                    del st.query_params["strategy"]
                except Exception:
                    pass
                st.rerun()

    if "gal_scaf_toggle" not in st.session_state:
        st.session_state["gal_scaf_toggle"] = False
    if "gal_half_sheet_toggle" not in st.session_state:
        st.session_state["gal_half_sheet_toggle"] = False

    with tb_c2:
        is_scaf_ws = st.checkbox(
            "Scaffolded Edition",
            key="gal_scaf_toggle",
            help="Adds sentence starters, word banks, and structured fill-in-the-blanks.",
        )
    with tb_c3:
        is_half_sheet = st.checkbox(
            "2-Up Half-Sheets",
            key="gal_half_sheet_toggle",
            help="Formats two identical compact worksheets onto one 8.5x11 page.",
        )

    is_doi_sec = (gal_ch_num == 18 or gal_sec_code.upper() == "DOI")
    selected_doi_paras = None
    if active_tile_code == "read_06_whole_section_cloze" and is_doi_sec:
        if "doi_selected_paras" not in st.session_state:
            st.session_state["doi_selected_paras"] = list(range(1, 33))

        with st.container(border=True):
            render_clean_html(
                """
                <div style="font-weight: 700; font-size: 1.0rem; color: #1e3a8a; margin-bottom: 0.25rem;">
                    Declaration of Independence Paragraph Selector
                </div>
                <div style="font-size: 0.82rem; color: #475569; margin-bottom: 0.75rem; line-height: 1.4;">
                    Select specific paragraphs to include in this Whole-Section CLOZE reading activity, or use the quick lesson presets below.
                </div>
                """
            )

            def _set_doi_preset(paras: List[int]) -> None:
                st.session_state["doi_selected_paras"] = list(paras)
                st.session_state["doi_multiselect_paras"] = list(paras)

            render_clean_html("<div style='font-size: 0.74rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>Quick Lesson Presets:</div>")
            p_c1, p_c2, p_c3, p_c4, p_c5 = st.columns(5)
            with p_c1:
                st.button("Foundations (¶1–¶2)", key="btn_doi_p1", use_container_width=True, on_click=_set_doi_preset, args=([1, 2],))
            with p_c2:
                st.button("Taxes & Troops (¶15–¶19)", key="btn_doi_p2", use_container_width=True, on_click=_set_doi_preset, args=([15, 16, 17, 18, 19],))
            with p_c3:
                st.button("War & Mercenaries (¶24–¶27)", key="btn_doi_p3", use_container_width=True, on_click=_set_doi_preset, args=([24, 25, 26, 27],))
            with p_c4:
                st.button("Resolution (¶30–¶32)", key="btn_doi_p4", use_container_width=True, on_click=_set_doi_preset, args=([30, 31, 32],))
            with p_c5:
                st.button("All 32 Paragraphs", key="btn_doi_p5", use_container_width=True, on_click=_set_doi_preset, args=(list(range(1, 33)),))

            if "doi_multiselect_paras" not in st.session_state:
                st.session_state["doi_multiselect_paras"] = list(st.session_state.get("doi_selected_paras", list(range(1, 33))))
            opt_dict = {item[0]: item for item in DOI_PARAGRAPH_OPTIONS}

            new_sel = st.multiselect(
                "Selected Paragraphs to Include:",
                options=list(range(1, 33)),
                format_func=lambda num: f"{opt_dict[num][1]} — \"{opt_dict[num][2][:65]}...\"" if num in opt_dict else f"¶{num}",
                key="doi_multiselect_paras",
            )
            if new_sel:
                st.session_state["doi_selected_paras"] = new_sel
                selected_doi_paras = sorted(new_sel)
            else:
                selected_doi_paras = list(range(1, 33))

            gal_cloze_density = st.session_state.get("gal_cloze_density", "standard")
            num_p = len(selected_doi_paras)
            target_b_lbl = "40 target blanks" if gal_cloze_density == "intensive" else "20 target blanks"
            if num_p <= 2:
                budget_badge = f"<span class='badge-pill badge-green' style='font-size: 0.82rem;'>1-Page Layout ({num_p} paragraphs • ~{target_b_lbl} + 2 comprehension questions)</span>"
            else:
                budget_badge = f"<span class='badge-pill badge-blue' style='font-size: 0.82rem;'>2-Page Front/Back Spread ({num_p} paragraphs • ~{target_b_lbl} + 2 comprehension questions)</span>"
            render_clean_html(f"<div style='margin-top: 0.40rem;'>{budget_badge}</div>")

    gal_cloze_density = st.session_state.get("gal_cloze_density", "standard")
    if active_tile_code == "read_06_whole_section_cloze":
        with st.container(border=True):
            c_den_lbl, c_den_rad = st.columns([1.2, 2.8])
            with c_den_lbl:
                render_clean_html("<div style='font-weight: 700; font-size: 0.90rem; color: #1e3a8a; margin-top: 4px;'>CLOZE Blank Density:</div>")
            with c_den_rad:
                if "gal_cloze_density_selector" not in st.session_state:
                    st.session_state["gal_cloze_density_selector"] = "Intensive (40 Blanks)" if gal_cloze_density == "intensive" else "Standard (20 Blanks)"
                sel_d = st.radio(
                    "CLOZE Blank Density",
                    options=["Standard (20 Blanks)", "Intensive (40 Blanks)"],
                    horizontal=True,
                    key="gal_cloze_density_selector",
                    label_visibility="collapsed",
                )
                gal_cloze_density = "intensive" if "Intensive" in sel_d else "standard"
                st.session_state["gal_cloze_density"] = gal_cloze_density

            if gal_cloze_density == "intensive":
                st.caption("**Intensive Mode Active (40 Blanks):** Maximizes active reading engagement (~20 blanks per page). Scaffolded Edition includes a 20-word bank on Page 1 and Page 2.")
            else:
                st.caption("**Standard Mode Active (20 Blanks):** Balanced pacing (~10 blanks per page) with 2 text-dependent comprehension questions on Page 2.")

    with tb_c4:
        if active_tile_code != "ro_02_multi_section_cause_effect":
            if st.button("Add to Packet Builder", key="btn_gal_add_to_pkt", use_container_width=True, help="Append this worksheet to your Modular Packet Builder tray"):
                existing_tray = list(st.session_state.get("tray_pages") or [])
                if st.session_state.get("tray_chapter_num") != gal_ch_num:
                    existing_tray = []
                    st.session_state["tray_chapter_num"] = gal_ch_num
                existing_tray.append({
                    "page_mode": "standalone",
                    "spread_id": "",
                    "spread_side": "left",
                    "major_section": get_major_section_key(gal_selected_sec),
                    "blocks": [{
                        "section_meta": gal_selected_sec,
                        "strategy_type": active_cat_key,
                        "strategy_code": active_tile_code,
                        "is_scaffolded": bool(is_scaf_ws),
                        "raw_passage_md": gal_raw_md,
                        "cloze_density": gal_cloze_density,
                        "selected_paragraphs": selected_doi_paras,
                    }],
                })
                st.session_state["tray_pages"] = existing_tray
                st.session_state["active_tray_idx"] = len(existing_tray) - 1
                st.session_state["active_block_idx"] = 0
                st.session_state["pkt_has_manual_edits"] = True
                st.session_state["gal_added_flash"] = (gal_sec_code, active_tile["name"])
                st.rerun()

    added_flash = st.session_state.get("gal_added_flash")
    if added_flash:
        flash_sec, flash_name = added_flash if isinstance(added_flash, tuple) else (gal_sec_code, active_tile["name"])
        fc1, fc2 = st.columns([3.0, 1.2])
        with fc1:
            st.success(f"Added Sec. {flash_sec} ({flash_name}) to Packet Builder.")
        with fc2:
            if st.button("Open Packet Builder ->", key="btn_jump_to_pkt_after_add", type="primary", use_container_width=True):
                st.session_state.pop("gal_added_flash", None)
                st.session_state["nav_view"] = "packet"
                st.rerun()

    cur_lang = st.session_state.get("handout_language", "en")
    if active_tile_code == "ro_02_multi_section_cause_effect":
        secs_to_use = gal_selected_secs[:3] if len(gal_selected_secs) >= 2 else (gal_ch_sections[:2] if len(gal_ch_sections) >= 2 else gal_selected_secs)
        handout_data = build_multi_section_strategy_handout(
            section_metas=secs_to_use,
            strategy_code=active_tile_code,
            is_scaffolded=is_scaf_ws,
            lang=cur_lang,
        )
        gal_sec_code = handout_data["section_code"]
    else:
        secs_to_use = [gal_selected_sec]
        handout_data = build_standalone_strategy_handout(
            section_meta=gal_selected_sec,
            strategy_category=active_cat_key,
            strategy_code=active_tile_code,
            markdown_text=gal_raw_md,
            is_scaffolded=is_scaf_ws,
            lang=cur_lang,
            selected_paragraphs=selected_doi_paras,
            cloze_density=gal_cloze_density,
        )
        gal_sec_code = str(gal_selected_sec["section_code"])

    std_md = handout_data["student_standard_md"]
    scaf_md = handout_data["student_scaffolded_md"]
    ex_md = handout_data["exemplar_md"]

    active_student_md = scaf_md if is_scaf_ws else std_md
    student_html = format_booklet_for_web(active_student_md)
    teacher_html = format_booklet_for_web(ex_md)

    if is_half_sheet:
        student_html = format_half_sheet_2up(student_html)
        teacher_html = format_half_sheet_2up(teacher_html)

    hs_suffix = "_2Up_HalfSheet" if is_half_sheet else ""
    density_suffix = "_Intensive40" if (active_tile_code == "read_06_whole_section_cloze" and gal_cloze_density == "intensive") else ""
    student_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}{density_suffix}_Student{hs_suffix}.pdf"
    teacher_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}{density_suffix}_Exemplar{hs_suffix}.pdf"
    bundle_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Bundle{hs_suffix}.zip"

    def _upload_gallery_to_drive(s_pdf: bytes, t_pdf: bytes) -> Dict[str, Any]:
        drive_service = get_gdrive_service()
        ch_title = chapters_map[gal_ch_num]["chapter_title"]
        if active_tile_code == "ro_02_multi_section_cause_effect":
            target_f_id, target_f_path, _ = get_target_multi_section_folder(
                drive_service,
                chapter_num=gal_ch_num,
                chapter_title=ch_title,
            )
        else:
            target_f_id, target_f_path, _ = get_target_section_folder(
                drive_service,
                chapter_num=gal_ch_num,
                chapter_title=ch_title,
                section_code=gal_sec_code,
                section_title=gal_selected_sec["title"],
            )
        res = upload_packet_bundle_to_google_drive(
            service=drive_service,
            student_pdf_bytes=s_pdf,
            student_filename=student_filename,
            teacher_pdf_bytes=t_pdf,
            teacher_filename=teacher_filename,
            parent_folder_id=target_f_id,
            folder_path_display=target_f_path,
        )
        return {
            "folder_path": target_f_path,
            "student_link": res["student"]["link"],
            "teacher_link": res["teacher"]["link"],
        }

    render_lazy_pdf_export_bar(
        state_key="gal_compiled_pdfs",
        student_html=student_html,
        teacher_html=teacher_html,
        student_title=f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Student{hs_suffix}",
        teacher_title=f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Exemplar{hs_suffix}",
        student_filename=student_filename,
        teacher_filename=teacher_filename,
        bundle_filename=bundle_filename,
        drive_upload_fn=_upload_gallery_to_drive,
        drive_button_key="btn_gdrive_gallery",
    )

    render_clean_html("<div style='height: 10px;'></div>")
    edition_desc = "Scaffolded" if is_scaf_ws else "Standard"
    layout_desc = "2-Up Half-Sheet" if is_half_sheet else "Full Page"

    ws_tab1, ws_tab2, ws_tab3 = st.tabs([
        f"Student Handout Preview ({edition_desc} — {layout_desc})",
        f"Teacher Answer Key & Student Exemplar ({layout_desc})",
        "Textbook Source Passage Grounding",
    ])
    with ws_tab1:
        render_clean_html(student_html)
        if not is_scaf_ws:
            with st.expander("Compare with Scaffolded Support Edition"):
                alt_html = format_booklet_for_web(scaf_md)
                if is_half_sheet:
                    alt_html = format_half_sheet_2up(alt_html)
                render_clean_html(alt_html)
        else:
            with st.expander("Compare with Standard Edition"):
                alt_html = format_booklet_for_web(std_md)
                if is_half_sheet:
                    alt_html = format_half_sheet_2up(alt_html)
                render_clean_html(alt_html)

    with ws_tab2:
        render_clean_html(teacher_html)

    with ws_tab3:
        if active_tile_code == "ro_02_multi_section_cause_effect":
            combined_md_parts = []
            for s in secs_to_use:
                txt = load_section_markdown(s)
                if txt:
                    combined_md_parts.append(f"# Section {s['section_code']}: {s['title']} (pp. {s['printed_pages']})\n\n{txt}")
            multi_raw_md = "\n\n---\n\n".join(combined_md_parts)
            if multi_raw_md:
                with st.container(height=520):
                    st.markdown(multi_raw_md)
            else:
                st.warning("Textbook passage markdown files could not be loaded.")
        else:
            if gal_raw_md:
                with st.container(height=520):
                    st.markdown(gal_raw_md)
            else:
                st.warning("Textbook passage markdown file could not be loaded.")
