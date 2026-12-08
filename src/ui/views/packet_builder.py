"""Pathway 1: Modular Curriculum Packet Builder view."""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

import streamlit as st

from src.packet_builder import (
    auto_pack_major_section_spread,
    build_major_section_spread_pages,
    build_packed_page_content,
    estimate_page_fill_pct,
    get_major_section_key,
    get_page_blocks,
    group_sections_by_major,
    merge_tray_pages,
    reorder_tray_pages,
    split_block_to_standalone_page,
)
from src.strategy_thumbnails import get_tile_by_code
from src.ui.components import (
    STRATEGY_CATEGORY_FILTER_OPTIONS,
    filter_strategy_tiles_by_category,
    render_clean_html,
    render_context_popover,
    render_language_radio,
    render_logout_button,
    render_packet_strategy_gallery,
    show_page_preview_modal,
)
from src.ui.data import DOI_PARAGRAPH_OPTIONS, load_section_markdown, resolve_file_path
from src.ui.draft_controls import render_drafts_drawer
from src.ui.state import clear_editor_widget_states, reset_chapter_state
from src.ui.tray_component import render_interactive_page_tray


def render_packet_builder_view(
    chapters_map: Dict[int, Dict[str, Any]],
    sorted_chapter_nums: List[int],
    selected_ch_num: int,
    ch_sections: List[Dict[str, Any]],
    display_unit: str,
    eq_text: str,
) -> None:
    """Renders Pathway 1: Modular Curriculum Packet Builder."""
    b_col1, b_col_ch, b_col_lang, b_col3, b_col4 = st.columns([0.95, 2.05, 1.35, 0.75, 0.75])
    with b_col1:
        if st.button("<- Main Menu", use_container_width=True, key="btn_back_packet"):
            st.session_state["nav_view"] = "home"
            st.rerun()

    with b_col_ch:
        cur_ch_idx = sorted_chapter_nums.index(selected_ch_num) if selected_ch_num in sorted_chapter_nums else 0

        def _on_pkt_ch_change() -> None:
            cand = st.session_state.get("pkt_top_ch_select")
            if cand is not None and cand in chapters_map and cand != selected_ch_num:
                if st.session_state.get("pkt_has_manual_edits"):
                    st.session_state["pending_ch_switch"] = cand
                else:
                    reset_chapter_state(cand)

        st.selectbox(
            "Chapter:",
            options=sorted_chapter_nums,
            index=cur_ch_idx,
            format_func=lambda n: (
                f"Ch {n:02d}: Declaration of Independence"
                if (n == 18 or "Declaration" in chapters_map[n]["chapter_title"])
                else f"Ch {n:02d}: {chapters_map[n]['chapter_title']}"
            ),
            key="pkt_top_ch_select",
            on_change=_on_pkt_ch_change,
            label_visibility="collapsed",
        )

    with b_col_lang:
        render_clean_html("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Worksheet Language</div>")
        render_language_radio("Worksheet Language", key="packet_lang_toggle", label_visibility="collapsed")

    with b_col3:
        render_context_popover(display_unit, eq_text)

    with b_col4:
        render_logout_button("packet_logout_btn")

    # Inline Chapter Switch confirmation guard when manual edits exist
    pending_ch = st.session_state.get("pending_ch_switch")
    if pending_ch is not None and pending_ch in chapters_map:
        st.warning(f"You have custom edits in Chapter {selected_ch_num:02d}. Switch to Chapter {pending_ch:02d} and discard current tray changes?")
        cc1, cc2, _ = st.columns([1.0, 1.0, 3.0])
        with cc1:
            if st.button("Confirm Chapter Switch", key="btn_confirm_ch_sw", type="primary", use_container_width=True):
                st.session_state.pop("pending_ch_switch", None)
                st.session_state["pkt_has_manual_edits"] = False
                reset_chapter_state(pending_ch)
                st.rerun()
        with cc2:
            if st.button("Cancel", key="btn_cancel_ch_sw", use_container_width=True):
                st.session_state.pop("pending_ch_switch", None)
                st.session_state["pkt_top_ch_select"] = selected_ch_num
                st.rerun()

    major_groups = group_sections_by_major(ch_sections)
    major_keys_avail = [g["major_key"] for g in major_groups]
    major_group_map = {g["major_key"]: g for g in major_groups}

    def _build_major_spread(mkey: str) -> List[Dict[str, Any]]:
        grp = major_group_map.get(mkey)
        if not grp:
            return []
        return build_major_section_spread_pages(
            sections_in_major=grp["sections"],
            chapter_num=selected_ch_num,
            major_key=mkey,
            resolve_md_fn=resolve_file_path,
            is_scaffolded=False,
        )

    def _build_chapter_spreads() -> List[Dict[str, Any]]:
        pages_out: List[Dict[str, Any]] = []
        for grp in major_groups:
            pages_out.extend(
                build_major_section_spread_pages(
                    sections_in_major=grp["sections"],
                    chapter_num=selected_ch_num,
                    major_key=grp["major_key"],
                    resolve_md_fn=resolve_file_path,
                    is_scaffolded=False,
                )
            )
        return pages_out

    def _build_standalone_section_pages(sec_meta: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        target_s = sec_meta or (ch_sections[0] if ch_sections else None)
        if not target_s:
            return []
        raw_md = load_section_markdown(target_s)
        return [{
            "page_mode": "standalone",
            "spread_id": "",
            "spread_side": "left",
            "major_section": get_major_section_key(target_s),
            "blocks": [{
                "section_meta": target_s,
                "strategy_type": "central_idea",
                "strategy_code": "ci_01_subheading_gist",
                "is_scaffolded": False,
                "raw_passage_md": raw_md,
                "cloze_density": "standard",
                "selected_paragraphs": None,
            }],
        }]

    def _normalize_session_tray() -> None:
        raw_tray = st.session_state.get("tray_pages") or []
        norm_tray: List[Dict[str, Any]] = []
        for p in raw_tray:
            blks = get_page_blocks(p)
            if blks:
                norm_tray.append({
                    "page_mode": p.get("page_mode", "packed" if len(blks) > 1 else "standalone"),
                    "spread_id": p.get("spread_id", ""),
                    "spread_side": p.get("spread_side", "left"),
                    "major_section": p.get("major_section", ""),
                    "blocks": blks,
                })
        st.session_state["tray_pages"] = norm_tray

    if "pkt_include_cover" not in st.session_state:
        st.session_state["pkt_include_cover"] = False
    if "pkt_cover_style" not in st.session_state:
        st.session_state["pkt_cover_style"] = "central_idea_tracker"
    if "pkt_footer_style" not in st.session_state:
        st.session_state["pkt_footer_style"] = "gb_01_points_stamp"
    if "pkt_scope_choice" not in st.session_state:
        st.session_state["pkt_scope_choice"] = "Major Section Spread (2 Pages)"

    if "tray_pages" not in st.session_state or st.session_state.get("tray_chapter_num") != selected_ch_num:
        first_mkey = major_keys_avail[0] if major_keys_avail else "1"
        st.session_state["tray_pages"] = _build_major_spread(first_mkey)
        st.session_state["tray_chapter_num"] = selected_ch_num
        st.session_state["active_tray_idx"] = 0
        st.session_state["active_block_idx"] = 0
        st.session_state["selected_major_key"] = first_mkey
        st.session_state["pkt_scope_choice"] = "Major Section Spread (2 Pages)"
        st.session_state["packet_scope_radio"] = "Major Section Spread (2 Pages)"
        st.session_state["pkt_include_cover"] = False
        st.session_state["include_cover_toggle"] = False
        st.session_state["pkt_has_manual_edits"] = False
        st.session_state.pop("cached_modular_result", None)
    else:
        _normalize_session_tray()

    if "include_cover_toggle" not in st.session_state:
        st.session_state["include_cover_toggle"] = bool(st.session_state.get("pkt_include_cover", False))

    tray_pages = st.session_state["tray_pages"]
    raw_idx = st.session_state.get("active_tray_idx", 0)
    if not isinstance(raw_idx, int) or raw_idx < 0:
        raw_idx = 0
    active_idx = min(raw_idx, len(tray_pages) - 1) if tray_pages else 0
    st.session_state["active_tray_idx"] = active_idx

    active_page_blocks = get_page_blocks(tray_pages[active_idx]) if tray_pages else []
    raw_blk_idx = st.session_state.get("active_block_idx", 0)
    if not isinstance(raw_blk_idx, int) or raw_blk_idx < 0:
        raw_blk_idx = 0
    if active_page_blocks and raw_blk_idx >= len(active_page_blocks):
        raw_blk_idx = len(active_page_blocks) - 1
    elif not active_page_blocks:
        raw_blk_idx = 0
    st.session_state["active_block_idx"] = raw_blk_idx
    active_block_idx = raw_blk_idx

    # Collapsible Drafts Drawer (keeps Step 1 above the fold)
    render_drafts_drawer(selected_ch_num, tray_pages, chapters_map)

    # ── Step 1: Packet Scope & Spread Selection (Single Consolidated Control) ──
    st.markdown("#### Step 1: Choose Packet Scope & Target Section")

    SCOPE_OPTIONS = [
        "Major Section Spread (2 Pages)",
        "Chapter Booklet (2-Page Spreads)",
        "Standalone Pages (1 Section / Page)",
    ]
    if st.session_state.get("pkt_scope_choice") not in SCOPE_OPTIONS:
        st.session_state["pkt_scope_choice"] = SCOPE_OPTIONS[0]
    if st.session_state.get("packet_scope_radio") not in SCOPE_OPTIONS:
        st.session_state["packet_scope_radio"] = st.session_state["pkt_scope_choice"]

    def _apply_packet_scope(scope_name: str, major_key_override: Optional[str] = None) -> None:
        clear_editor_widget_states()
        st.session_state.pop("last_merge_undo", None)
        st.session_state.pop("tray_merge_notice", None)
        st.session_state["pkt_scope_choice"] = scope_name
        st.session_state["pkt_has_manual_edits"] = False
        if scope_name == "Chapter Booklet (2-Page Spreads)":
            st.session_state["tray_pages"] = _build_chapter_spreads()
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = True
            st.session_state["include_cover_toggle"] = True
        elif scope_name == "Standalone Pages (1 Section / Page)":
            cur_sec = None
            if tray_pages and 0 <= active_idx < len(tray_pages):
                blks = get_page_blocks(tray_pages[active_idx])
                if blks:
                    cur_sec = blks[0].get("section_meta")
            st.session_state["tray_pages"] = _build_standalone_section_pages(cur_sec or (ch_sections[0] if ch_sections else None))
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = False
            st.session_state["include_cover_toggle"] = False
        else:
            mkey = major_key_override or st.session_state.get("selected_major_key") or (major_keys_avail[0] if major_keys_avail else "1")
            st.session_state["selected_major_key"] = mkey
            st.session_state["tray_pages"] = _build_major_spread(mkey)
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = False
            st.session_state["include_cover_toggle"] = False

    def _request_scope_change(scope_name: str, major_key_override: Optional[str] = None) -> None:
        if st.session_state.get("pkt_has_manual_edits"):
            st.session_state["pending_scope_overwrite"] = (scope_name, major_key_override)
        else:
            _apply_packet_scope(scope_name, major_key_override=major_key_override)

    def on_packet_scope_change() -> None:
        _request_scope_change(st.session_state.get("packet_scope_radio", SCOPE_OPTIONS[0]))

    def on_major_section_select_change() -> None:
        mkey = st.session_state.get("packet_major_sec_select")
        if mkey in major_group_map:
            st.session_state["selected_major_key"] = mkey
            st.session_state["packet_scope_radio"] = "Major Section Spread (2 Pages)"
            _request_scope_change("Major Section Spread (2 Pages)", major_key_override=mkey)

    sc_c1, sc_c2 = st.columns([2.1, 1.1])
    with sc_c1:
        st.radio(
            "Packet Scope:",
            options=SCOPE_OPTIONS,
            horizontal=True,
            key="packet_scope_radio",
            on_change=on_packet_scope_change,
        )
    with sc_c2:
        if major_groups:
            cur_mkey = st.session_state.get("selected_major_key", major_keys_avail[0])
            m_idx = major_keys_avail.index(cur_mkey) if cur_mkey in major_keys_avail else 0
            st.selectbox(
                "Target Major Section:",
                options=major_keys_avail,
                index=m_idx,
                format_func=lambda k: major_group_map[k]["label"],
                key="packet_major_sec_select",
                on_change=on_major_section_select_change,
                help="Auto-packs all subsections in this major section onto a 2-page spread.",
            )

    pending_scope = st.session_state.get("pending_scope_overwrite")
    if pending_scope is not None:
        ps_name, ps_mkey = pending_scope
        st.warning(f"Replace your current custom pages with '{ps_name}'?")
        ow1, ow2, _ = st.columns([1.0, 1.0, 3.0])
        with ow1:
            if st.button("Confirm Replace", key="btn_confirm_scope_ow", type="primary", use_container_width=True):
                st.session_state.pop("pending_scope_overwrite", None)
                _apply_packet_scope(ps_name, major_key_override=ps_mkey)
                st.rerun()
        with ow2:
            if st.button("Keep Custom Pages", key="btn_cancel_scope_ow", use_container_width=True):
                st.session_state.pop("pending_scope_overwrite", None)
                st.session_state["packet_scope_radio"] = st.session_state.get("pkt_scope_choice", SCOPE_OPTIONS[0])
                st.rerun()

    def _find_spread_partner_idx(pages_list: List[Dict[str, Any]], idx: int) -> Optional[int]:
        if not (0 <= idx < len(pages_list)):
            return None
        p = pages_list[idx]
        sid, side = p.get("spread_id"), p.get("spread_side")
        if p.get("page_mode") != "packed" or not sid:
            return None
        target_side = "right" if side == "left" else "left"
        for cand in (idx + 1, idx - 1):
            if 0 <= cand < len(pages_list):
                cp = pages_list[cand]
                if cp.get("spread_id") == sid and cp.get("spread_side") == target_side:
                    return cand
        for j, cp in enumerate(pages_list):
            if j != idx and cp.get("spread_id") == sid and cp.get("spread_side") == target_side:
                return j
        return None

    tray_pages = st.session_state.get("tray_pages") or []
    total_pages = len(tray_pages)
    if tray_pages and active_idx >= total_pages:
        active_idx = total_pages - 1
        st.session_state["active_tray_idx"] = active_idx

    # ── Step 2: Dynamic Horizontal Spread & Page Tray ──
    render_clean_html("<div style='height: 10px;'></div>")
    include_cov_now = bool(st.session_state.get("pkt_include_cover", False) and total_pages >= 2)
    total_with_cover = total_pages + (1 if include_cov_now else 0)
    total_sheets = (total_with_cover + 1) // 2

    t_head_c1, t_head_c2 = st.columns([2.3, 1.7])
    with t_head_c1:
        st.markdown("#### Step 2: Arrange & Customize Pages")
        st.caption("Click a page to edit, drag to reorder, or hold one page over another for ~1.5s to merge them onto one sheet.")
    with t_head_c2:
        if total_pages > 4:
            jp_prev, jp_sel, jp_next = st.columns([0.6, 2.2, 0.6])
            with jp_prev:
                if st.button("Prev", key="btn_tray_prev_quick", disabled=(active_idx == 0), use_container_width=True):
                    st.session_state["active_tray_idx"] = max(0, active_idx - 1)
                    st.session_state["active_block_idx"] = 0
                    st.rerun()
            with jp_sel:
                def on_tray_jump_change() -> None:
                    val = st.session_state.get("tray_jump_selector")
                    if isinstance(val, int) and 0 <= val < len(st.session_state.get("tray_pages", [])):
                        st.session_state["active_tray_idx"] = val
                        st.session_state["active_block_idx"] = 0

                def _fmt_tray_jump(idx: int) -> str:
                    pg = tray_pages[idx]
                    blks = get_page_blocks(pg)
                    codes = ", ".join(str(b.get("section_meta", {}).get("section_code", "?")) for b in blks)
                    side_t = "Left" if pg.get("spread_side") == "left" else "Right"
                    if pg.get("page_mode") == "packed":
                        mode_t = f" ({side_t})" if pg.get("spread_id") else " (Combined)"
                    else:
                        mode_t = ""
                    return f"Page {idx + 1}{mode_t}: Sec {codes}"

                st.session_state["tray_jump_selector"] = active_idx
                st.selectbox(
                    "Quick Jump:",
                    options=list(range(total_pages)),
                    format_func=_fmt_tray_jump,
                    key="tray_jump_selector",
                    on_change=on_tray_jump_change,
                    label_visibility="collapsed",
                )
            with jp_next:
                if st.button("Next", key="btn_tray_next_quick", disabled=(active_idx >= total_pages - 1), use_container_width=True):
                    st.session_state["active_tray_idx"] = min(total_pages - 1, active_idx + 1)
                    st.session_state["active_block_idx"] = 0
                    st.rerun()

    preview_modal_target = None
    tray_action = render_interactive_page_tray(
        tray_pages=tray_pages,
        active_idx=active_idx,
        key="packet_page_tray",
    )

    if tray_action:
        act_id = tray_action.get("id")
        if act_id != st.session_state.get("_last_tray_action_id"):
            st.session_state["_last_tray_action_id"] = act_id
            act_type = tray_action.get("type")

            if act_type == "select":
                sel_i = int(tray_action.get("idx", -1))
                if 0 <= sel_i < len(tray_pages):
                    if sel_i != active_idx:
                        st.session_state["active_tray_idx"] = sel_i
                        st.session_state["active_block_idx"] = 0
                        st.rerun()
                    else:
                        preview_modal_target = (tray_pages[sel_i], sel_i + 1)

            elif act_type == "delete":
                del_i = int(tray_action.get("idx", -1))
                if len(tray_pages) > 1 and 0 <= del_i < len(tray_pages):
                    clear_editor_widget_states()
                    st.session_state["pkt_has_manual_edits"] = True
                    st.session_state.pop("last_merge_undo", None)
                    st.session_state.pop("tray_merge_notice", None)
                    tray_pages.pop(del_i)
                    st.session_state["active_tray_idx"] = max(0, min(active_idx, len(tray_pages) - 1))
                    st.session_state["active_block_idx"] = 0
                    st.rerun()

            elif act_type == "add_spread":
                clear_editor_widget_states()
                st.session_state["pkt_has_manual_edits"] = True
                st.session_state.pop("tray_merge_notice", None)
                used_majors = {p.get("major_section") for p in tray_pages if p.get("major_section")}
                next_mkey = next(
                    (k for k in major_keys_avail if k not in used_majors),
                    major_keys_avail[0] if major_keys_avail else "1",
                )
                new_spread = _build_major_spread(next_mkey)
                if new_spread:
                    base_sid = new_spread[0]["spread_id"]
                    existing_sids = {p.get("spread_id") for p in tray_pages}
                    suffix, final_sid = 2, base_sid
                    while final_sid in existing_sids:
                        final_sid = f"{base_sid}_v{suffix}"
                        suffix += 1
                    for sp in new_spread:
                        sp["spread_id"] = final_sid
                    st.session_state["tray_pages"].extend(new_spread)
                    st.session_state["active_tray_idx"] = len(st.session_state["tray_pages"]) - len(new_spread)
                    st.session_state["active_block_idx"] = 0
                st.rerun()

            elif act_type == "reorder":
                src_i = int(tray_action.get("source_idx", -1))
                ins_i = int(tray_action.get("insert_idx", -1))
                try:
                    reordered_pages, new_pos, changed = reorder_tray_pages(tray_pages, src_i, ins_i)
                except ValueError:
                    changed = False
                    reordered_pages, new_pos = tray_pages, active_idx
                if changed:
                    clear_editor_widget_states()
                    st.session_state["pkt_has_manual_edits"] = True
                    st.session_state["tray_pages"] = reordered_pages
                    st.session_state["active_tray_idx"] = new_pos
                    st.session_state["active_block_idx"] = 0
                    st.session_state.pop("last_merge_undo", None)
                    st.session_state.pop("tray_merge_notice", None)
                    st.rerun()

            elif act_type == "merge":
                src_i = int(tray_action.get("source_idx", -1))
                tgt_i = int(tray_action.get("target_idx", -1))
                undo_snapshot = {
                    "tray_pages": copy.deepcopy(tray_pages),
                    "active_tray_idx": active_idx,
                    "active_block_idx": active_block_idx,
                }
                try:
                    merged_pages, new_tgt_idx = merge_tray_pages(tray_pages, src_i, tgt_i)
                except ValueError as merge_err:
                    st.warning(str(merge_err))
                else:
                    clear_editor_widget_states()
                    st.session_state["pkt_has_manual_edits"] = True
                    st.session_state["tray_pages"] = merged_pages
                    st.session_state["active_tray_idx"] = new_tgt_idx
                    st.session_state["active_block_idx"] = 0
                    st.session_state["last_merge_undo"] = undo_snapshot
                    merged_blks = get_page_blocks(merged_pages[new_tgt_idx])
                    merged_codes = ", ".join(
                        str(b.get("section_meta", {}).get("section_code", "?")) for b in merged_blks
                    )
                    st.session_state["tray_merge_notice"] = (
                        f"Merged Page {src_i + 1} into Page {new_tgt_idx + 1} "
                        f"(Sec {merged_codes} - {len(merged_blks)} stacked blocks on 1 page)."
                    )
                    st.rerun()

    merge_notice = st.session_state.get("tray_merge_notice")
    if merge_notice:
        mn_c1, mn_c2, mn_c3 = st.columns([3.4, 0.85, 0.65])
        with mn_c1:
            render_clean_html(
                f'<div style="background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #2563eb; '
                f'border-radius: 8px; padding: 0.45rem 0.75rem; font-size: 0.84rem; color: #1e3a8a; font-weight: 600;">'
                f"{merge_notice}</div>"
            )
        with mn_c2:
            if st.session_state.get("last_merge_undo") and st.button(
                "Undo Merge",
                key="btn_undo_tray_merge",
                use_container_width=True,
            ):
                snap = st.session_state.pop("last_merge_undo")
                st.session_state.pop("tray_merge_notice", None)
                clear_editor_widget_states()
                st.session_state["tray_pages"] = snap["tray_pages"]
                st.session_state["active_tray_idx"] = snap["active_tray_idx"]
                st.session_state["active_block_idx"] = snap["active_block_idx"]
                st.rerun()
        with mn_c3:
            if st.button("Dismiss", key="btn_dismiss_merge_notice", use_container_width=True):
                st.session_state.pop("tray_merge_notice", None)
                st.session_state.pop("last_merge_undo", None)
                st.rerun()

    add_bar_c1, add_bar_c2 = st.columns([2.6, 1.0])
    with add_bar_c1:
        cover_note = " (includes Front Cover for facing-page double-sided spreads)" if include_cov_now else ""
        st.caption(f"Total Packet: {total_with_cover} pages ({total_sheets} double-sided sheets){cover_note}")
    with add_bar_c2:
        if st.button("+ Add Standalone Page (1 Sec)", key="btn_add_standalone_page", use_container_width=True):
            clear_editor_widget_states()
            st.session_state["pkt_has_manual_edits"] = True
            fallback_sec = ch_sections[0] if ch_sections else {}
            last_blks = get_page_blocks(tray_pages[-1]) if tray_pages else []
            sec_target = last_blks[-1]["section_meta"] if last_blks else fallback_sec
            st.session_state["tray_pages"].append({
                "page_mode": "standalone",
                "spread_id": "",
                "spread_side": "left",
                "major_section": "",
                "blocks": [{
                    "section_meta": sec_target,
                    "strategy_type": "central_idea",
                    "strategy_code": "ci_01_subheading_gist",
                    "is_scaffolded": False,
                    "raw_passage_md": load_section_markdown(sec_target),
                    "cloze_density": "standard",
                    "selected_paragraphs": None,
                }],
            })
            st.session_state["active_tray_idx"] = len(st.session_state["tray_pages"]) - 1
            st.session_state["active_block_idx"] = 0
            st.rerun()

    render_clean_html("<div style='height: 6px;'></div>")

    # ── Active Page & Subsection Block Editor ──
    if tray_pages and 0 <= active_idx < len(tray_pages):
        active_p = tray_pages[active_idx]
        active_blocks = get_page_blocks(active_p)
        active_p["blocks"] = active_blocks
        if active_block_idx >= len(active_blocks):
            active_block_idx = max(0, len(active_blocks) - 1)
            st.session_state["active_block_idx"] = active_block_idx

        partner_idx = _find_spread_partner_idx(tray_pages, active_idx)
        is_packed_spread = (active_p.get("page_mode") == "packed" and partner_idx is not None)
        cur_side = active_p.get("spread_side", "left")
        _, _, cur_fill_pct = estimate_page_fill_pct(active_p)

        with st.container(border=True):
            if active_p.get("page_mode") == "packed":
                if active_p.get("spread_id"):
                    side_desc = (
                        "Left Page (with Name/Date Header)"
                        if cur_side == "left"
                        else "Right Page (No Name Header)"
                    )
                else:
                    side_desc = "Combined Page (with Name/Date Header)"
            else:
                side_desc = "Standalone Full Page"
            fill_badge_bg = "#dcfce7" if cur_fill_pct <= 92 else ("#fef3c7" if cur_fill_pct <= 106 else "#fee2e2")
            fill_badge_fg = "#166534" if cur_fill_pct <= 92 else ("#92400e" if cur_fill_pct <= 106 else "#991b1b")

            hdr_c1, hdr_c2 = st.columns([3.0, 1.1])
            with hdr_c1:
                render_clean_html(
                    f"""
                    <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.4rem;">
                        <span style="font-size: 1.05rem; font-weight: 700; color: #1e3a8a;">Editing Page {active_idx + 1} of {total_pages}</span>
                        <span class="badge-pill badge-gray">{side_desc}</span>
                        <span class="badge-pill" style="background: {fill_badge_bg}; color: {fill_badge_fg};">Est. Page Fit: {cur_fill_pct}%</span>
                    </div>
                    """
                )
            with hdr_c2:
                if st.button("Preview Selected Page", key=f"btn_preview_active_pg_{active_idx}", use_container_width=True):
                    preview_modal_target = (active_p, active_idx + 1)

            if is_packed_spread and partner_idx is not None:
                left_idx = active_idx if cur_side == "left" else partner_idx
                right_idx = partner_idx if cur_side == "left" else active_idx
                left_pg, right_pg = tray_pages[left_idx], tray_pages[right_idx]
                l_codes = ", ".join(str(b["section_meta"].get("section_code", "?")) for b in get_page_blocks(left_pg))
                r_codes = ", ".join(str(b["section_meta"].get("section_code", "?")) for b in get_page_blocks(right_pg))
                _, _, l_pct = estimate_page_fill_pct(left_pg)
                _, _, r_pct = estimate_page_fill_pct(right_pg)

                sb_c1, sb_c2 = st.columns([2.6, 1.0])
                with sb_c1:
                    render_clean_html(
                        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 0.42rem 0.70rem; font-size: 0.80rem; color: #334155;">'
                        f"<b>2-Page Spread Balance:</b> Page {left_idx + 1} (Left): <b>Sec {l_codes}</b> ({l_pct}%) &nbsp;|&nbsp; "
                        f"Page {right_idx + 1} (Right): <b>Sec {r_codes}</b> ({r_pct}%)"
                        f"</div>"
                    )
                with sb_c2:
                    if st.button("Auto-Balance Spread", key=f"btn_autobal_{active_idx}", use_container_width=True):
                        clear_editor_widget_states()
                        st.session_state["pkt_has_manual_edits"] = True
                        combined = get_page_blocks(left_pg) + get_page_blocks(right_pg)
                        repacked = auto_pack_major_section_spread(
                            blocks=combined,
                            spread_id=left_pg.get("spread_id", ""),
                            major_key=left_pg.get("major_section", ""),
                        )
                        if len(repacked) == 2:
                            tray_pages[left_idx]["blocks"] = repacked[0]["blocks"]
                            tray_pages[right_idx]["blocks"] = repacked[1]["blocks"]
                            st.session_state["active_block_idx"] = 0
                        st.rerun()

            blk_strip_cols = st.columns(len(active_blocks) + 1)
            for b_i, blk in enumerate(active_blocks):
                with blk_strip_cols[b_i]:
                    b_sec = str(blk["section_meta"].get("section_code", "?"))
                    b_tile = get_tile_by_code(blk.get("strategy_code", ""))
                    b_sname = b_tile["name"] if b_tile else blk.get("strategy_code", "")
                    scaf_dot = " [Scaf]" if blk.get("is_scaffolded") else ""
                    if st.button(
                        f"Sec {b_sec}: {b_sname}{scaf_dot}",
                        key=f"btn_sel_blk_{active_idx}_{b_i}",
                        type=("primary" if b_i == active_block_idx else "secondary"),
                        use_container_width=True,
                    ):
                        st.session_state["active_block_idx"] = b_i
                        st.rerun()
            with blk_strip_cols[-1]:
                if st.button("+ Add Subsection", key=f"btn_add_blk_{active_idx}", use_container_width=True, disabled=(len(active_blocks) >= 4)):
                    clear_editor_widget_states()
                    st.session_state["pkt_has_manual_edits"] = True
                    used_codes = {str(b["section_meta"].get("section_code", "")) for b in active_blocks}
                    next_sec = next((s for s in ch_sections if str(s.get("section_code", "")) not in used_codes), ch_sections[0] if ch_sections else active_blocks[-1]["section_meta"])
                    active_blocks.append({
                        "section_meta": next_sec,
                        "strategy_type": "central_idea",
                        "strategy_code": "ci_01_subheading_gist",
                        "is_scaffolded": False,
                        "raw_passage_md": load_section_markdown(next_sec),
                        "cloze_density": "standard",
                        "selected_paragraphs": None,
                    })
                    active_p["page_mode"] = "packed"
                    st.session_state["active_block_idx"] = len(active_blocks) - 1
                    st.rerun()

            if active_blocks and 0 <= active_block_idx < len(active_blocks):
                cur_blk = active_blocks[active_block_idx]
                cur_b_sec_code = str(cur_blk["section_meta"].get("section_code", "?"))

                mv_cols = st.columns([1.45, 0.85, 0.85, 0.95])
                with mv_cols[0]:
                    if is_packed_spread and partner_idx is not None:
                        can_move_partner = len(active_blocks) > 1
                        if cur_side == "left":
                            if st.button(f"Move Sec {cur_b_sec_code} to Page {partner_idx + 1} ->", key=f"btn_mv_right_{active_idx}_{active_block_idx}", disabled=not can_move_partner, use_container_width=True):
                                clear_editor_widget_states()
                                st.session_state["pkt_has_manual_edits"] = True
                                moved = active_blocks.pop(active_block_idx)
                                partner_blks = get_page_blocks(tray_pages[partner_idx])
                                partner_blks.insert(0, moved)
                                tray_pages[partner_idx]["blocks"] = partner_blks
                                st.session_state["active_tray_idx"] = partner_idx
                                st.session_state["active_block_idx"] = 0
                                st.rerun()
                        else:
                            if st.button(f"<- Move Sec {cur_b_sec_code} to Page {partner_idx + 1}", key=f"btn_mv_left_{active_idx}_{active_block_idx}", disabled=not can_move_partner, use_container_width=True):
                                clear_editor_widget_states()
                                st.session_state["pkt_has_manual_edits"] = True
                                moved = active_blocks.pop(active_block_idx)
                                partner_blks = get_page_blocks(tray_pages[partner_idx])
                                partner_blks.append(moved)
                                tray_pages[partner_idx]["blocks"] = partner_blks
                                st.session_state["active_tray_idx"] = partner_idx
                                st.session_state["active_block_idx"] = len(partner_blks) - 1
                                st.rerun()
                    elif len(active_blocks) > 1:
                        if st.button(
                            f"Split Sec {cur_b_sec_code} to Own Page",
                            key=f"btn_split_blk_{active_idx}_{active_block_idx}",
                            use_container_width=True,
                        ):
                            clear_editor_widget_states()
                            st.session_state["pkt_has_manual_edits"] = True
                            st.session_state.pop("last_merge_undo", None)
                            st.session_state.pop("tray_merge_notice", None)
                            updated_pages, new_pg_idx = split_block_to_standalone_page(
                                tray_pages, active_idx, active_block_idx
                            )
                            st.session_state["tray_pages"] = updated_pages
                            st.session_state["active_tray_idx"] = new_pg_idx
                            st.session_state["active_block_idx"] = 0
                            st.rerun()
                with mv_cols[1]:
                    if st.button("Move Up", key=f"btn_blk_up_{active_idx}_{active_block_idx}", disabled=(active_block_idx == 0), use_container_width=True):
                        clear_editor_widget_states()
                        st.session_state["pkt_has_manual_edits"] = True
                        active_blocks[active_block_idx - 1], active_blocks[active_block_idx] = active_blocks[active_block_idx], active_blocks[active_block_idx - 1]
                        st.session_state["active_block_idx"] = active_block_idx - 1
                        st.rerun()
                with mv_cols[2]:
                    if st.button("Move Down", key=f"btn_blk_dn_{active_idx}_{active_block_idx}", disabled=(active_block_idx >= len(active_blocks) - 1), use_container_width=True):
                        clear_editor_widget_states()
                        st.session_state["pkt_has_manual_edits"] = True
                        active_blocks[active_block_idx + 1], active_blocks[active_block_idx] = active_blocks[active_block_idx], active_blocks[active_block_idx + 1]
                        st.session_state["active_block_idx"] = active_block_idx + 1
                        st.rerun()
                with mv_cols[3]:
                    if st.button("Remove Block", key=f"btn_blk_rm_{active_idx}_{active_block_idx}", disabled=(len(active_blocks) <= 1), use_container_width=True):
                        clear_editor_widget_states()
                        st.session_state["pkt_has_manual_edits"] = True
                        active_blocks.pop(active_block_idx)
                        if len(active_blocks) == 1 and not active_p.get("spread_id"):
                            active_p["page_mode"] = "standalone"
                        st.session_state["active_block_idx"] = max(0, active_block_idx - 1)
                        st.rerun()

                ed_c1, ed_c2, ed_c3 = st.columns([1.15, 1.35, 1.0])

                def _on_blk_ch_change(p_i: int, b_i: int) -> None:
                    ch_num = st.session_state.get(f"ed_blk_ch_{p_i}_{b_i}")
                    if ch_num in chapters_map and chapters_map[ch_num]["sections"]:
                        first_s = chapters_map[ch_num]["sections"][0]
                        blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                        if 0 <= b_i < len(blks):
                            blks[b_i]["section_meta"] = first_s
                            blks[b_i]["raw_passage_md"] = load_section_markdown(first_s)
                            st.session_state[f"ed_blk_sec_{p_i}_{b_i}"] = first_s
                            st.session_state["pkt_has_manual_edits"] = True
                            st.session_state.pop("cached_modular_result", None)

                def _on_blk_sec_change(p_i: int, b_i: int) -> None:
                    sec_o = st.session_state.get(f"ed_blk_sec_{p_i}_{b_i}")
                    blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                    if sec_o and 0 <= b_i < len(blks):
                        blks[b_i]["section_meta"] = sec_o
                        blks[b_i]["raw_passage_md"] = load_section_markdown(sec_o)
                        st.session_state["pkt_has_manual_edits"] = True
                        st.session_state.pop("cached_modular_result", None)

                def _on_blk_scaf_change(p_i: int, b_i: int) -> None:
                    sc = bool(st.session_state.get(f"ed_blk_scaf_{p_i}_{b_i}", False))
                    blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                    if 0 <= b_i < len(blks):
                        blks[b_i]["is_scaffolded"] = sc
                        st.session_state["pkt_has_manual_edits"] = True
                        st.session_state.pop("cached_modular_result", None)

                with ed_c1:
                    cur_blk_ch = cur_blk["section_meta"].get("chapter_num", selected_ch_num)
                    ch_choice = st.selectbox(
                        "Chapter:",
                        options=sorted_chapter_nums,
                        index=sorted_chapter_nums.index(cur_blk_ch) if cur_blk_ch in sorted_chapter_nums else 0,
                        format_func=lambda n: f"Chapter {n:02d}: Declaration of Independence" if (n == 18 or "Declaration" in chapters_map[n]["chapter_title"]) else f"Chapter {n:02d}: {chapters_map[n]['chapter_title']}",
                        key=f"ed_blk_ch_{active_idx}_{active_block_idx}",
                        on_change=_on_blk_ch_change,
                        args=(active_idx, active_block_idx),
                    )
                with ed_c2:
                    avail_secs = chapters_map[ch_choice]["sections"]
                    cur_sec_code = str(cur_blk["section_meta"].get("section_code", ""))
                    sec_indices = [str(s["section_code"]) for s in avail_secs]
                    sec_default_idx = sec_indices.index(cur_sec_code) if cur_sec_code in sec_indices else 0
                    sec_choice = st.selectbox(
                        "Subsection:",
                        options=avail_secs,
                        index=sec_default_idx,
                        format_func=lambda s: f"Sec. {s['section_code']}: {s['title']} (pp. {s['printed_pages']})",
                        key=f"ed_blk_sec_{active_idx}_{active_block_idx}",
                        on_change=_on_blk_sec_change,
                        args=(active_idx, active_block_idx),
                    )
                    cur_blk["section_meta"] = sec_choice
                    cur_blk["raw_passage_md"] = load_section_markdown(sec_choice)

                scaf_key = f"ed_blk_scaf_{active_idx}_{active_block_idx}"
                if scaf_key not in st.session_state:
                    st.session_state[scaf_key] = bool(cur_blk.get("is_scaffolded", False))
                with ed_c3:
                    render_clean_html("<div style='height: 26px;'></div>")
                    scaf_checked = st.checkbox(
                        "Scaffolded Support Edition",
                        key=scaf_key,
                        on_change=_on_blk_scaf_change,
                        args=(active_idx, active_block_idx),
                    )
                    cur_blk["is_scaffolded"] = scaf_checked

                sel_strat = cur_blk.get("strategy_code", "ci_01_subheading_gist")
                is_doi_ed = (ch_choice == 18 or str(sec_choice.get("section_code", "")).upper() == "DOI")
                is_packed_slot = (len(active_blocks) >= 2 or active_p.get("page_mode") == "packed")

                if sel_strat == "read_06_whole_section_cloze":
                    if is_packed_slot:
                        st.info("Half-Page CLOZE Mode active: automatically selects core textbook paragraphs (~7–10 key blanks) so this subsection fits cleanly on the 2-page spread.")
                    else:
                        if is_doi_ed:
                            doi_ed_key = f"ed_blk_doi_paras_{active_idx}_{active_block_idx}"
                            if doi_ed_key not in st.session_state:
                                st.session_state[doi_ed_key] = list(cur_blk.get("selected_paragraphs") or [1, 2])
                            opt_dict_ed = {item[0]: item for item in DOI_PARAGRAPH_OPTIONS}
                            doi_ed_sel = st.multiselect(
                                "Selected Declaration Paragraphs (1–3 = 1 page, 4+ = 2 pages):",
                                options=list(range(1, 33)),
                                format_func=lambda num: f"{opt_dict_ed[num][1]} — \"{opt_dict_ed[num][2][:50]}...\"" if num in opt_dict_ed else f"¶{num}",
                                key=doi_ed_key,
                            )
                            cur_blk["selected_paragraphs"] = sorted(doi_ed_sel) if doi_ed_sel else [1, 2]

                        is_doi_ed_short = is_doi_ed and len(cur_blk.get("selected_paragraphs") or [1, 2]) <= 3
                        if not is_doi_ed_short:
                            den_key = f"ed_blk_cloze_density_{active_idx}_{active_block_idx}"
                            if den_key not in st.session_state:
                                cur_d = cur_blk.get("cloze_density", "standard")
                                st.session_state[den_key] = "Intensive (40 Blanks)" if cur_d == "intensive" else "Standard (20 Blanks)"
                            ed_sel_density = st.radio(
                                "CLOZE Blank Density:",
                                options=["Standard (20 Blanks)", "Intensive (40 Blanks)"],
                                horizontal=True,
                                key=den_key,
                            )
                            cur_blk["cloze_density"] = "intensive" if "Intensive" in ed_sel_density else "standard"
                        else:
                            cur_blk["cloze_density"] = "standard"

                render_clean_html("<hr style='margin: 0.55rem 0 0.65rem 0; border: none; border-top: 1px solid #e2e8f0;'/>")
                st.markdown(f"##### Choose Strategy for Sec. {sec_choice['section_code']} (Page {active_idx + 1})")
                pkt_cat_filter = st.radio(
                    "Filter Strategies by Category:",
                    options=STRATEGY_CATEGORY_FILTER_OPTIONS,
                    horizontal=True,
                    key="pkt_gal_cat_filter",
                    label_visibility="collapsed",
                )
                pkt_filtered_tiles = filter_strategy_tiles_by_category(pkt_cat_filter)

                def _on_apply_block_strategy(s_code: str, s_type: str) -> None:
                    blks = get_page_blocks(st.session_state["tray_pages"][active_idx])
                    if 0 <= active_block_idx < len(blks):
                        blks[active_block_idx]["strategy_code"] = s_code
                        blks[active_block_idx]["strategy_type"] = s_type
                        st.session_state["pkt_has_manual_edits"] = True
                        st.session_state.pop("cached_modular_result", None)

                render_packet_strategy_gallery(
                    tiles_list=pkt_filtered_tiles,
                    active_code=sel_strat,
                    key_prefix=f"pkt_{active_idx}_{active_block_idx}",
                    on_select_fn=_on_apply_block_strategy,
                )

    # ── Step 3: Cover Page & Footer Options ──
    def _sync_cover_toggle() -> None:
        st.session_state["pkt_include_cover"] = bool(st.session_state.get("include_cover_toggle", False))
        st.session_state.pop("cached_modular_result", None)

    def _sync_cover_style() -> None:
        st.session_state["pkt_cover_style"] = st.session_state.get("cover_style_select", "central_idea_tracker")
        st.session_state.pop("cached_modular_result", None)

    def _sync_footer_style() -> None:
        st.session_state["pkt_footer_style"] = st.session_state.get("footer_style_select", "gb_01_points_stamp")
        st.session_state.pop("cached_modular_result", None)

    st.markdown("#### Step 3: Cover Page & Footer Options (Optional)")
    with st.expander("Configure Front Cover Tracker & Page Footer Style", expanded=False):
        opt_c1, opt_c2 = st.columns(2)
        with opt_c1:
            include_cov = st.checkbox(
                "Include Front Cover Page (Cumulative Unit Study Guide)",
                key="include_cover_toggle",
                on_change=_sync_cover_toggle,
                help="When printed double-sided, the Front Cover sits on Sheet 1 Front so every 2-page spread opens facing left-to-right.",
            )
            st.session_state["pkt_include_cover"] = bool(include_cov)
            if include_cov and len(tray_pages) < 2:
                st.info("Front cover requires 2 or more content pages in the tray.")
            cover_style_opts = [
                ("Central Idea Study Guide Tracker (Recommended)", "central_idea_tracker"),
                ("Section Score & Stamp Table", "score_checklist"),
            ]
            cover_mode_choice = st.selectbox(
                "Cover Page Format:",
                options=[c[1] for c in cover_style_opts],
                format_func=lambda c: [x[0] for x in cover_style_opts if x[1] == c][0],
                key="cover_style_select",
                on_change=_sync_cover_style,
                disabled=not include_cov,
            )
            st.session_state["pkt_cover_style"] = cover_mode_choice
        with opt_c2:
            footer_opts = [
                ("Section Points Stamp Box (____/100)", "gb_01_points_stamp"),
                ("Blank Score Line (Score: _____)", "gb_02_blank_score"),
                ("Page Numbers Only", "none"),
            ]
            footer_mode_choice = st.selectbox(
                "Page Footer Style:",
                options=[f[1] for f in footer_opts],
                format_func=lambda f: [x[0] for x in footer_opts if x[1] == f][0],
                key="footer_style_select",
                on_change=_sync_footer_style,
            )
            st.session_state["pkt_footer_style"] = footer_mode_choice

    render_clean_html("<div style='height: 14px;'></div>")
    if not tray_pages:
        st.warning("Your dynamic page tray is currently empty. Add at least 1 page above to review and export.")
    else:
        if st.button(
            "Step 4: Review & Export Packet ->",
            key="btn_goto_packet_export",
            type="primary",
            use_container_width=True,
        ):
            st.session_state["nav_view"] = "packet_export"
            st.session_state["export_preview_idx"] = 0
            st.rerun()

    if preview_modal_target is not None:
        pg_obj, pg_num = preview_modal_target
        show_page_preview_modal(
            pg_obj,
            pg_num,
            st.session_state.get("pkt_footer_style", "gb_01_points_stamp"),
            build_packed_page_content,
            get_page_blocks,
        )
