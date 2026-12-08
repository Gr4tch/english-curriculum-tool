"""Packet Draft persistence UI controls (collapsible top-bar drawer, confirm delete, JSON backup)."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List

import streamlit as st

from src.exporters.gdrive_client import ROOT_FOLDER_NAME
from src.packet_storage import (
    delete_packet_draft,
    deserialize_packet_draft,
    format_saved_timestamp,
    list_saved_packet_drafts,
    load_packet_draft,
    save_packet_draft,
    serialize_packet_draft,
)
from src.ui.components import render_clean_html
from src.ui.data import resolve_file_path
from src.ui.state import clear_editor_widget_states

logger = logging.getLogger(__name__)


def get_saved_drafts_cached(force_refresh: bool = False) -> List[Dict[str, Any]]:
    """Loads saved packet drafts once per session (and refreshes on save/delete/refresh)."""
    if force_refresh or "saved_packet_drafts_cache" not in st.session_state:
        try:
            st.session_state["saved_packet_drafts_cache"] = list_saved_packet_drafts(include_drive=True)
        except Exception as e:
            logger.warning(f"Could not list saved packet drafts: {e}")
            st.session_state["saved_packet_drafts_cache"] = list_saved_packet_drafts(include_drive=False)
    return st.session_state.get("saved_packet_drafts_cache") or []


def apply_hydrated_draft_to_session(hydrated: Dict[str, Any]) -> None:
    """Restores a deserialized packet draft into st.session_state and clears stale widget keys."""
    clear_editor_widget_states()

    st.session_state["selected_ch_num"] = hydrated["chapter_num"]
    st.session_state["tray_chapter_num"] = hydrated["chapter_num"]
    st.session_state["tray_pages"] = hydrated["tray_pages"]
    st.session_state["active_tray_idx"] = 0
    st.session_state["active_block_idx"] = 0
    st.session_state["pkt_scope_choice"] = hydrated["packet_scope"]
    st.session_state["selected_major_key"] = hydrated["selected_major_key"]
    st.session_state["pkt_include_cover"] = bool(hydrated["include_cover"])
    st.session_state["pkt_cover_style"] = hydrated["cover_style"]
    st.session_state["pkt_footer_style"] = hydrated["footer_style"]

    lang_code = "es" if hydrated.get("handout_language") == "es" else "en"
    st.session_state["handout_language"] = lang_code
    st.session_state["active_draft_id"] = hydrated["draft_id"]
    st.session_state["active_draft_name"] = hydrated["name"]
    st.session_state["active_draft_saved_at"] = hydrated.get("saved_at", "")
    st.session_state["_pending_draft_sync"] = True

    if hydrated.get("warnings"):
        st.session_state["pkt_draft_warnings"] = hydrated["warnings"]


def save_active_packet_draft(
    draft_name: str,
    selected_ch_num: int,
    save_as_new: bool = False,
) -> Dict[str, Any]:
    """Serializes and saves the current Packet Builder configuration to Google Drive + local cache."""
    clean_name = (draft_name or "").strip() or f"Chapter {selected_ch_num:02d} Packet Draft"
    existing_id = st.session_state.get("active_draft_id", "")
    existing_name = st.session_state.get("active_draft_name", "")
    reuse_id = existing_id if (not save_as_new and existing_id and clean_name == existing_name) else None

    draft_payload = serialize_packet_draft(
        name=clean_name,
        tray_pages=st.session_state.get("tray_pages") or [],
        chapter_num=st.session_state.get("selected_ch_num", selected_ch_num),
        packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
        selected_major_key=st.session_state.get("selected_major_key", "1"),
        handout_language=st.session_state.get("handout_language", "en"),
        include_cover=bool(st.session_state.get("pkt_include_cover", False)),
        cover_style=st.session_state.get("pkt_cover_style", "central_idea_tracker"),
        footer_style=st.session_state.get("pkt_footer_style", "gb_01_points_stamp"),
        draft_id=reuse_id,
    )
    res = save_packet_draft(draft_payload, sync_drive=True)
    st.session_state["active_draft_id"] = draft_payload["draft_id"]
    st.session_state["active_draft_name"] = draft_payload["name"]
    st.session_state["active_draft_saved_at"] = draft_payload["saved_at"]
    st.session_state["_pending_draft_name_sync"] = draft_payload["name"]
    get_saved_drafts_cached(force_refresh=True)
    return {**res, "draft": draft_payload}


def render_drafts_drawer(
    selected_ch_num: int,
    tray_pages: List[Dict[str, Any]],
    chapters_map: Dict[int, Dict[str, Any]],
) -> None:
    """
    Renders a compact, collapsible Save & Resume Packet Drafts drawer at the top of Packet Builder
    so Step 1 remains immediately visible above the fold.
    """
    saved_drafts = get_saved_drafts_cached(force_refresh=False)
    cur_draft_id = st.session_state.get("active_draft_id", "")
    cur_draft_name = st.session_state.get("active_draft_name", "")
    cur_draft_saved_at = st.session_state.get("active_draft_saved_at", "")
    default_draft_title = cur_draft_name or (
        f"Chapter {selected_ch_num:02d} Packet ({st.session_state.get('pkt_scope_choice', 'Spread').split('(')[0].strip()})"
    )
    if "pkt_draft_name_input" not in st.session_state:
        st.session_state["pkt_draft_name_input"] = default_draft_title

    status_lbl = (
        f"Saved: {cur_draft_name} ({format_saved_timestamp(cur_draft_saved_at)})"
        if (cur_draft_id and cur_draft_saved_at)
        else "Unsaved Working Draft"
    )

    if st.session_state.get("pkt_draft_warnings"):
        for w_msg in st.session_state.pop("pkt_draft_warnings"):
            st.warning(w_msg)

    if st.session_state.get("pkt_save_flash"):
        f_lvl, f_msg = st.session_state.pop("pkt_save_flash")
        if f_lvl == "success":
            st.success(f_msg)
        elif f_lvl == "info":
            st.info(f_msg)
        else:
            st.error(f_msg)

    with st.expander(f"Save & Resume Packet Drafts ({len(saved_drafts)} Saved) — {status_lbl}", expanded=False):
        sv_c1, sv_c2, sv_c3 = st.columns([2.1, 0.85, 0.85])
        with sv_c1:
            draft_name_val = st.text_input(
                "Packet Draft Name",
                key="pkt_draft_name_input",
                placeholder="e.g., Ch 05 Full Unit Booklet (Period 2)",
                label_visibility="collapsed",
            )
        with sv_c2:
            save_btn_lbl = "Update Saved Draft" if (cur_draft_id and draft_name_val.strip() == cur_draft_name) else "Save Draft"
            if st.button(save_btn_lbl, key="btn_save_pkt_draft", type="primary", use_container_width=True, disabled=(not tray_pages)):
                with st.spinner("Saving packet draft..."):
                    sv_res = save_active_packet_draft(draft_name_val, selected_ch_num, save_as_new=False)
                if sv_res.get("saved_drive"):
                    st.session_state["pkt_save_flash"] = ("success", f"Saved '{sv_res['draft']['name']}' to Google Drive and local storage.")
                elif sv_res.get("saved_local"):
                    st.session_state["pkt_save_flash"] = ("info", f"Saved '{sv_res['draft']['name']}' locally. (Google Drive sync unavailable right now.)")
                else:
                    st.session_state["pkt_save_flash"] = ("error", "Could not save draft. Use Download Draft (.json) below as a backup.")
                st.rerun()
        with sv_c3:
            if st.button("Save as Copy", key="btn_save_pkt_copy", use_container_width=True, disabled=(not tray_pages)):
                copy_title = draft_name_val.strip() or default_draft_title
                if copy_title == cur_draft_name:
                    copy_title = f"{copy_title} (Copy)"
                with st.spinner("Saving copy of packet draft..."):
                    sv_res = save_active_packet_draft(copy_title, selected_ch_num, save_as_new=True)
                if sv_res.get("saved_drive"):
                    st.session_state["pkt_save_flash"] = ("success", f"Saved new draft '{sv_res['draft']['name']}' to Google Drive.")
                elif sv_res.get("saved_local"):
                    st.session_state["pkt_save_flash"] = ("info", f"Saved new draft '{sv_res['draft']['name']}' locally.")
                st.rerun()

        lib_top1, lib_top2 = st.columns([2.6, 1.0])
        with lib_top1:
            st.caption(f"Drafts sync automatically to Google Drive (`{ROOT_FOLDER_NAME}/_Saved Packet Drafts`).")
        with lib_top2:
            if st.button("Refresh Saved List", key="btn_refresh_drafts", use_container_width=True):
                with st.spinner("Checking Google Drive for saved drafts..."):
                    get_saved_drafts_cached(force_refresh=True)
                st.rerun()

        if not saved_drafts:
            st.info("No saved packet drafts yet. Enter a name above and click Save Draft.")
        else:
            confirm_del_id = st.session_state.get("confirm_delete_draft_id", "")
            for d_idx, d_item in enumerate(saved_drafts):
                did = d_item["draft_id"]
                d_name = d_item["name"]
                d_ch = d_item["chapter_num"]
                d_pgs = d_item["page_count"] + (1 if d_item.get("include_cover") else 0)
                d_secs = d_item.get("section_codes") or []
                sec_span = f"Sec {d_secs[0]}–{d_secs[-1]}" if len(d_secs) > 1 else (f"Sec {d_secs[0]}" if d_secs else "")
                d_lang = "ES" if d_item.get("handout_language") == "es" else "EN"
                d_ts = format_saved_timestamp(d_item.get("saved_at", ""))
                d_src = d_item.get("source", "Local")
                is_loaded_now = (did == cur_draft_id)

                row_c1, row_c2, row_c3 = st.columns([2.6, 0.7, 0.95])
                with row_c1:
                    active_pill = '<span class="badge-pill" style="background: #dbeafe; color: #1e3a8a; font-size: 0.68rem; padding: 1px 6px; margin-left: 4px;">Open</span>' if is_loaded_now else ""
                    src_bg = "#dcfce7" if d_src == "Google Drive" else "#f1f5f9"
                    src_fg = "#166534" if d_src == "Google Drive" else "#475569"
                    render_clean_html(
                        f'<div style="padding: 0.25rem 0;">'
                        f'<div style="font-size: 0.88rem; font-weight: 700; color: #0f172a;">{d_name}{active_pill}</div>'
                        f'<div style="font-size: 0.75rem; color: #475569;">'
                        f'Ch {d_ch:02d} &bull; {d_pgs} pgs{" &bull; " + sec_span if sec_span else ""} &bull; {d_lang} &bull; Saved {d_ts} '
                        f'<span style="background: {src_bg}; color: {src_fg}; padding: 1px 6px; border-radius: 999px; font-size: 0.68rem; font-weight: 600; margin-left: 4px;">{d_src}</span>'
                        f'</div></div>'
                    )
                with row_c2:
                    if st.button("Load", key=f"btn_load_draft_{d_idx}_{did}", type=("secondary" if is_loaded_now else "primary"), use_container_width=True):
                        try:
                            raw_draft = load_packet_draft(did, drive_file_id=d_item.get("drive_file_id", ""))
                            hydrated = deserialize_packet_draft(raw_draft, chapters_map, resolve_md_fn=resolve_file_path)
                            apply_hydrated_draft_to_session(hydrated)
                            st.session_state["pkt_save_flash"] = ("success", f"Loaded saved packet '{hydrated['name']}'.")
                            st.rerun()
                        except Exception as load_err:
                            st.error(f"Could not load draft '{d_name}': {load_err}")
                with row_c3:
                    if confirm_del_id == did:
                        dc1, dc2 = st.columns(2)
                        with dc1:
                            if st.button("Confirm", key=f"btn_confirm_del_{d_idx}_{did}", type="primary", use_container_width=True):
                                delete_packet_draft(did, drive_file_id=d_item.get("drive_file_id", ""))
                                st.session_state.pop("confirm_delete_draft_id", None)
                                if cur_draft_id == did:
                                    st.session_state["active_draft_id"] = ""
                                    st.session_state["active_draft_saved_at"] = ""
                                get_saved_drafts_cached(force_refresh=True)
                                st.rerun()
                        with dc2:
                            if st.button("Cancel", key=f"btn_cancel_del_{d_idx}_{did}", use_container_width=True):
                                st.session_state.pop("confirm_delete_draft_id", None)
                                st.rerun()
                    else:
                        if st.button("Delete", key=f"btn_del_draft_{d_idx}_{did}", use_container_width=True):
                            st.session_state["confirm_delete_draft_id"] = did
                            st.rerun()

        render_clean_html("<hr style='margin: 0.55rem 0; border: none; border-top: 1px solid #e2e8f0;'/>")
        bk_c1, bk_c2 = st.columns([1.15, 1.85])
        with bk_c1:
            cur_export_json = json.dumps(
                serialize_packet_draft(
                    name=draft_name_val.strip() or default_draft_title,
                    tray_pages=tray_pages,
                    chapter_num=selected_ch_num,
                    packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
                    selected_major_key=st.session_state.get("selected_major_key", "1"),
                    handout_language=st.session_state.get("handout_language", "en"),
                    include_cover=bool(st.session_state.get("pkt_include_cover", False)),
                    cover_style=st.session_state.get("pkt_cover_style", "central_idea_tracker"),
                    footer_style=st.session_state.get("pkt_footer_style", "gb_01_points_stamp"),
                    draft_id=cur_draft_id or None,
                ),
                indent=2,
                ensure_ascii=False,
            )
            safe_dl_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", (draft_name_val.strip() or f"Ch{selected_ch_num:02d}_Packet_Draft"))
            st.download_button(
                "Download Draft (.json)",
                data=cur_export_json.encode("utf-8"),
                file_name=f"{safe_dl_name}.json",
                mime="application/json",
                use_container_width=True,
                help="Save a portable backup file of your current packet selections to your computer.",
            )
        with bk_c2:
            uploaded_draft = st.file_uploader(
                "Import Packet Draft (.json)",
                type=["json"],
                key="pkt_import_draft_uploader",
                label_visibility="collapsed",
            )
            if uploaded_draft is not None:
                up_sig = f"{uploaded_draft.name}_{uploaded_draft.size}"
                if st.session_state.get("_last_imported_draft_sig") != up_sig:
                    try:
                        parsed_up = json.loads(uploaded_draft.getvalue().decode("utf-8"))
                        hydrated_up = deserialize_packet_draft(parsed_up, chapters_map, resolve_md_fn=resolve_file_path)
                        st.session_state["_last_imported_draft_sig"] = up_sig
                        apply_hydrated_draft_to_session(hydrated_up)
                        st.session_state["pkt_save_flash"] = ("success", f"Imported packet draft '{hydrated_up['name']}'.")
                        st.rerun()
                    except Exception as imp_err:
                        st.error(f"Could not import draft file: {imp_err}")


def render_export_draft_save_bar(
    selected_ch_num: int,
    tray_pages: List[Dict[str, Any]],
    base_name: str,
    cur_lang: str,
    include_cov: bool,
    cov_mode: str,
    foot_mode: str,
) -> None:
    """Compact draft save & JSON backup bar on the Packet Export screen."""
    exp_default_name = st.session_state.get("active_draft_name") or base_name.replace("_", " ")
    if "pkt_export_draft_name_input" not in st.session_state:
        st.session_state["pkt_export_draft_name_input"] = exp_default_name

    exp_sv_c1, exp_sv_c2, exp_sv_c3 = st.columns([2.2, 1.0, 1.0])
    with exp_sv_c1:
        exp_draft_name = st.text_input(
            "Save Packet Draft Name:",
            key="pkt_export_draft_name_input",
            placeholder="Name this packet draft to resume later...",
            label_visibility="collapsed",
        )
    with exp_sv_c2:
        if st.button("Save Packet Draft", key="btn_save_draft_from_export", use_container_width=True):
            with st.spinner("Saving packet draft..."):
                sv_res = save_active_packet_draft(exp_draft_name, selected_ch_num, save_as_new=False)
            if sv_res.get("saved_drive"):
                st.success(f"Saved draft '{sv_res['draft']['name']}' to Google Drive (`{ROOT_FOLDER_NAME}/_Saved Packet Drafts`).")
            elif sv_res.get("saved_local"):
                st.info(f"Saved draft '{sv_res['draft']['name']}' locally.")
            else:
                st.error("Could not save draft right now.")
    with exp_sv_c3:
        exp_draft_json = json.dumps(
            serialize_packet_draft(
                name=exp_draft_name.strip() or exp_default_name,
                tray_pages=tray_pages,
                chapter_num=st.session_state.get("selected_ch_num", selected_ch_num),
                packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
                selected_major_key=st.session_state.get("selected_major_key", "1"),
                handout_language=cur_lang,
                include_cover=include_cov,
                cover_style=cov_mode,
                footer_style=foot_mode,
                draft_id=st.session_state.get("active_draft_id") or None,
            ),
            indent=2,
            ensure_ascii=False,
        )
        st.download_button(
            "Download Draft (.json)",
            data=exp_draft_json.encode("utf-8"),
            file_name=f"{base_name}_Draft.json",
            mime="application/json",
            use_container_width=True,
        )
