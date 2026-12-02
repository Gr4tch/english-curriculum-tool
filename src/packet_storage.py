"""
Packet Draft Persistence & Synchronization Engine.
Allows teachers to save, reload, update, export, import, and delete in-progress
Modular Packet Builder drafts with automatic Google Drive cloud sync + local backup.
"""

import io
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from googleapiclient.http import MediaIoBaseUpload

from doc_exporter import (
    ROOT_FOLDER_NAME,
    get_gdrive_service,
    get_or_create_folder,
)
from src.packet_builder import get_page_blocks

logger = logging.getLogger(__name__)

LOCAL_DRAFTS_DIR = Path("output/saved_packets")
DRIVE_DRAFTS_FOLDER_NAME = "_Saved Packet Drafts"
DRAFT_SCHEMA_VERSION = 2


def _slugify_draft_name(name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "packet").strip().lower()).strip("_")
    return (clean[:42] or "packet")


def generate_draft_id(name: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{_slugify_draft_name(name)}_{ts}"


def format_saved_timestamp(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%b %d, %I:%M %p").replace(" 0", " ")
    except Exception:
        return iso_str[:16]


def serialize_packet_draft(
    name: str,
    tray_pages: List[Dict[str, Any]],
    chapter_num: int,
    packet_scope: str = "Major Section Spread (2 Pages)",
    selected_major_key: str = "1",
    handout_language: str = "en",
    include_cover: bool = False,
    cover_style: str = "central_idea_tracker",
    footer_style: str = "gb_01_points_stamp",
    draft_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Serializes the active Packet Builder state into a compact, portable JSON-safe dict.
    Raw textbook passage text is intentionally omitted and re-hydrated on load from the catalog.
    """
    clean_name = (name or "").strip() or f"Chapter {chapter_num:02d} Packet Draft"
    final_id = (draft_id or "").strip() or generate_draft_id(clean_name)

    serialized_pages: List[Dict[str, Any]] = []
    sec_codes_seen: List[str] = []

    for p in tray_pages or []:
        blocks_out: List[Dict[str, Any]] = []
        for b in get_page_blocks(p):
            s_meta = b.get("section_meta") or {}
            sc = str(s_meta.get("section_code", ""))
            if sc and sc not in sec_codes_seen:
                sec_codes_seen.append(sc)
            blocks_out.append({
                "chapter_num": int(s_meta.get("chapter_num", chapter_num)),
                "section_code": sc,
                "strategy_type": b.get("strategy_type", "central_idea"),
                "strategy_code": b.get("strategy_code", "ci_01_subheading_gist"),
                "is_scaffolded": bool(b.get("is_scaffolded", False)),
                "cloze_density": b.get("cloze_density", "standard"),
                "selected_paragraphs": b.get("selected_paragraphs"),
            })
        if blocks_out:
            serialized_pages.append({
                "page_mode": p.get("page_mode", "packed" if len(blocks_out) > 1 else "standalone"),
                "spread_id": p.get("spread_id", ""),
                "spread_side": p.get("spread_side", "left"),
                "major_section": p.get("major_section", ""),
                "blocks": blocks_out,
            })

    return {
        "schema_version": DRAFT_SCHEMA_VERSION,
        "draft_id": final_id,
        "name": clean_name,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "chapter_num": int(chapter_num),
        "packet_scope": packet_scope,
        "selected_major_key": str(selected_major_key or "1"),
        "handout_language": "es" if handout_language == "es" else "en",
        "include_cover": bool(include_cover),
        "cover_style": cover_style or "central_idea_tracker",
        "footer_style": footer_style or "gb_01_points_stamp",
        "page_count": len(serialized_pages),
        "section_codes": sec_codes_seen,
        "pages": serialized_pages,
    }


def deserialize_packet_draft(
    draft_data: Dict[str, Any],
    chapters_map: Dict[int, Dict[str, Any]],
    resolve_md_fn: Optional[Callable[[Optional[str]], Path]] = None,
) -> Dict[str, Any]:
    """
    Re-hydrates a saved packet draft dict into live tray_pages and Packet Builder settings
    using the current curriculum catalog.
    """
    if not isinstance(draft_data, dict) or not draft_data.get("pages"):
        raise ValueError("Invalid packet draft format: missing 'pages' list.")

    # Build quick lookup (chapter_num, section_code) -> section_meta
    sec_lookup: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for ch_n, ch_obj in chapters_map.items():
        for sec in ch_obj.get("sections", []):
            sec_lookup[(int(ch_n), str(sec.get("section_code", "")))] = sec

    sorted_chs = sorted(chapters_map.keys())
    fallback_ch = sorted_chs[0] if sorted_chs else 5
    draft_ch = int(draft_data.get("chapter_num", fallback_ch))
    if draft_ch not in chapters_map:
        draft_ch = fallback_ch

    rebuilt_pages: List[Dict[str, Any]] = []
    for p_raw in draft_data.get("pages", []):
        raw_blocks = p_raw.get("blocks") or []
        live_blocks: List[Dict[str, Any]] = []
        for b_raw in raw_blocks:
            b_ch = int(b_raw.get("chapter_num", draft_ch))
            b_sc = str(b_raw.get("section_code", ""))
            sec_meta = sec_lookup.get((b_ch, b_sc))
            if not sec_meta:
                # Fallback to first section in that chapter or active chapter
                ch_secs = chapters_map.get(b_ch, chapters_map.get(draft_ch, {})).get("sections", [])
                sec_meta = ch_secs[0] if ch_secs else None
            if not sec_meta:
                continue

            raw_md = ""
            md_file = sec_meta.get("md_file")
            if md_file:
                md_p = resolve_md_fn(md_file) if resolve_md_fn else Path(md_file)
                if md_p and md_p.exists():
                    try:
                        raw_md = md_p.read_text(encoding="utf-8")
                    except Exception:
                        raw_md = ""

            live_blocks.append({
                "section_meta": sec_meta,
                "strategy_type": b_raw.get("strategy_type", "central_idea"),
                "strategy_code": b_raw.get("strategy_code", "ci_01_subheading_gist"),
                "is_scaffolded": bool(b_raw.get("is_scaffolded", False)),
                "raw_passage_md": raw_md,
                "cloze_density": b_raw.get("cloze_density", "standard"),
                "selected_paragraphs": b_raw.get("selected_paragraphs"),
            })

        if live_blocks:
            rebuilt_pages.append({
                "page_mode": p_raw.get("page_mode", "packed" if len(live_blocks) > 1 else "standalone"),
                "spread_id": p_raw.get("spread_id", ""),
                "spread_side": p_raw.get("spread_side", "left"),
                "major_section": str(p_raw.get("major_section", "")),
                "blocks": live_blocks,
            })

    if not rebuilt_pages:
        raise ValueError("Could not match any sections in this draft to the active textbook catalog.")

    return {
        "draft_id": str(draft_data.get("draft_id", generate_draft_id(draft_data.get("name", "packet")))),
        "name": str(draft_data.get("name", f"Chapter {draft_ch:02d} Packet Draft")),
        "saved_at": str(draft_data.get("saved_at", "")),
        "chapter_num": draft_ch,
        "packet_scope": draft_data.get("packet_scope", "Major Section Spread (2 Pages)"),
        "selected_major_key": str(draft_data.get("selected_major_key", "1")),
        "handout_language": "es" if draft_data.get("handout_language") == "es" else "en",
        "include_cover": bool(draft_data.get("include_cover", False)),
        "cover_style": draft_data.get("cover_style", "central_idea_tracker"),
        "footer_style": draft_data.get("footer_style", "gb_01_points_stamp"),
        "tray_pages": rebuilt_pages,
    }


def _get_drive_drafts_folder(service) -> str:
    """Returns the Google Drive folder ID for '#US History Curriculum Materials/_Saved Packet Drafts'."""
    root_id, _ = get_or_create_folder(service, ROOT_FOLDER_NAME, parent_id=None)
    drafts_id, _ = get_or_create_folder(service, DRIVE_DRAFTS_FOLDER_NAME, parent_id=root_id)
    return drafts_id


def save_packet_draft(
    draft_data: Dict[str, Any],
    sync_drive: bool = True,
) -> Dict[str, Any]:
    """
    Saves a serialized packet draft locally and synchronizes it to Google Drive
    so saved drafts persist across browser sessions and Streamlit Cloud restarts.
    """
    draft_id = str(draft_data.get("draft_id") or generate_draft_id(draft_data.get("name", "packet")))
    draft_data["draft_id"] = draft_id
    filename = f"{draft_id}.json"
    payload_str = json.dumps(draft_data, indent=2, ensure_ascii=False)

    saved_local = False
    saved_drive = False
    drive_file_id = ""
    drive_error = ""

    # 1. Local cache save
    try:
        LOCAL_DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
        (LOCAL_DRAFTS_DIR / filename).write_text(payload_str, encoding="utf-8")
        saved_local = True
    except Exception as e:
        logger.warning(f"Local draft save failed for {filename}: {e}")

    # 2. Google Drive cloud sync
    if sync_drive:
        try:
            service = get_gdrive_service()
            folder_id = _get_drive_drafts_folder(service)
            safe_fn = filename.replace("'", "\\'")
            q = f"name = '{safe_fn}' and '{folder_id}' in parents and trashed = false"
            res = service.files().list(q=q, fields="files(id, name)").execute()
            existing = res.get("files", [])

            media = MediaIoBaseUpload(
                io.BytesIO(payload_str.encode("utf-8")),
                mimetype="application/json",
                resumable=False,
            )
            if existing:
                drive_file_id = existing[0]["id"]
                service.files().update(
                    fileId=drive_file_id,
                    media_body=media,
                    fields="id",
                ).execute()
            else:
                created = service.files().create(
                    body={"name": filename, "parents": [folder_id], "mimeType": "application/json"},
                    media_body=media,
                    fields="id",
                ).execute()
                drive_file_id = created.get("id", "")
            saved_drive = True
        except Exception as e:
            drive_error = str(e)
            logger.info(f"Google Drive draft sync skipped/failed: {e}")

    return {
        "draft_id": draft_id,
        "saved_local": saved_local,
        "saved_drive": saved_drive,
        "drive_file_id": drive_file_id,
        "drive_error": drive_error,
    }


def _extract_draft_summary(data: Dict[str, Any], source: str, drive_file_id: str = "") -> Dict[str, Any]:
    pages = data.get("pages") or []
    sec_codes = data.get("section_codes") or []
    if not sec_codes:
        for p in pages:
            for b in p.get("blocks", []):
                sc = str(b.get("section_code", ""))
                if sc and sc not in sec_codes:
                    sec_codes.append(sc)
    return {
        "draft_id": str(data.get("draft_id", "")),
        "name": str(data.get("name", "Untitled Packet")),
        "saved_at": str(data.get("saved_at", "")),
        "chapter_num": int(data.get("chapter_num", 5)),
        "handout_language": str(data.get("handout_language", "en")),
        "include_cover": bool(data.get("include_cover", False)),
        "page_count": int(data.get("page_count", len(pages))),
        "section_codes": sec_codes,
        "source": source,
        "drive_file_id": drive_file_id,
    }


def list_saved_packet_drafts(include_drive: bool = True) -> List[Dict[str, Any]]:
    """
    Returns all saved packet drafts merged across local disk and Google Drive,
    deduplicated by draft_id (keeping newest saved_at), sorted newest-first.
    """
    merged: Dict[str, Dict[str, Any]] = {}

    # 1. Read local drafts
    if LOCAL_DRAFTS_DIR.exists():
        for jf in LOCAL_DRAFTS_DIR.glob("*.json"):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                did = str(data.get("draft_id") or jf.stem)
                data["draft_id"] = did
                merged[did] = _extract_draft_summary(data, source="Local")
            except Exception as e:
                logger.warning(f"Skipping unreadable local draft {jf.name}: {e}")

    # 2. Read Google Drive drafts and mirror into local cache for fast reloads
    if include_drive:
        try:
            service = get_gdrive_service()
            folder_id = _get_drive_drafts_folder(service)
            q = f"'{folder_id}' in parents and trashed = false and name contains '.json'"
            res = service.files().list(
                q=q,
                fields="files(id, name, modifiedTime)",
                orderBy="modifiedTime desc",
                pageSize=50,
            ).execute()
            for fobj in res.get("files", []):
                fid = fobj["id"]
                try:
                    raw_bytes = service.files().get_media(fileId=fid).execute()
                    text = raw_bytes.decode("utf-8") if isinstance(raw_bytes, (bytes, bytearray)) else str(raw_bytes)
                    data = json.loads(text)
                    did = str(data.get("draft_id") or Path(fobj["name"]).stem)
                    data["draft_id"] = did
                    drive_summary = _extract_draft_summary(data, source="Google Drive", drive_file_id=fid)

                    prev = merged.get(did)
                    if not prev or drive_summary["saved_at"] >= prev["saved_at"]:
                        merged[did] = drive_summary
                        # Mirror to local cache
                        try:
                            LOCAL_DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
                            (LOCAL_DRAFTS_DIR / f"{did}.json").write_text(text, encoding="utf-8")
                        except Exception:
                            pass
                    else:
                        # Local is newer, still preserve drive_file_id for delete/sync
                        prev["drive_file_id"] = fid
                        prev["source"] = "Google Drive"
                except Exception as fe:
                    logger.warning(f"Could not read Drive draft {fobj.get('name')}: {fe}")
        except Exception as e:
            logger.info(f"Google Drive draft listing skipped/unavailable: {e}")

    drafts = list(merged.values())
    drafts.sort(key=lambda d: d.get("saved_at", ""), reverse=True)
    return drafts


def load_packet_draft(draft_id: str, drive_file_id: str = "") -> Dict[str, Any]:
    """Loads the full JSON dict for a saved packet draft by draft_id."""
    local_path = LOCAL_DRAFTS_DIR / f"{draft_id}.json"
    if local_path.exists():
        return json.loads(local_path.read_text(encoding="utf-8"))

    if drive_file_id:
        service = get_gdrive_service()
        raw_bytes = service.files().get_media(fileId=drive_file_id).execute()
        text = raw_bytes.decode("utf-8") if isinstance(raw_bytes, (bytes, bytearray)) else str(raw_bytes)
        data = json.loads(text)
        try:
            LOCAL_DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
            local_path.write_text(text, encoding="utf-8")
        except Exception:
            pass
        return data

    raise FileNotFoundError(f"Saved packet draft '{draft_id}' was not found.")


def delete_packet_draft(draft_id: str, drive_file_id: str = "") -> Dict[str, bool]:
    """Deletes a saved packet draft from local storage and Google Drive (if synced)."""
    deleted_local = False
    deleted_drive = False

    local_path = LOCAL_DRAFTS_DIR / f"{draft_id}.json"
    if local_path.exists():
        try:
            local_path.unlink()
            deleted_local = True
        except Exception as e:
            logger.warning(f"Could not delete local draft {local_path}: {e}")

    try:
        service = get_gdrive_service()
        target_fid = drive_file_id
        if not target_fid:
            folder_id = _get_drive_drafts_folder(service)
            safe_fn = f"{draft_id}.json".replace("'", "\\'")
            q = f"name = '{safe_fn}' and '{folder_id}' in parents and trashed = false"
            res = service.files().list(q=q, fields="files(id)").execute()
            files = res.get("files", [])
            if files:
                target_fid = files[0]["id"]
        if target_fid:
            service.files().delete(fileId=target_fid).execute()
            deleted_drive = True
    except Exception as e:
        logger.info(f"Google Drive draft delete skipped/failed: {e}")

    return {"deleted_local": deleted_local, "deleted_drive": deleted_drive}
