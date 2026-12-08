"""
Locked-down Google Drive API v3 client, folder hierarchy manager, and file upserter.
Supports Streamlit secrets, environment variables, and project-local token files,
with proper OAuth expiry parsing, Drive query escaping, and private-by-default permissions.
"""

from __future__ import annotations

import io
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import googleapiclient.discovery
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.http import MediaIoBaseUpload

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ROOT_FOLDER_NAME = "#US History Curriculum Materials"

LOCAL_TOKEN_PATHS = [
    PROJECT_ROOT / "output" / "gdrive_token.json",
    PROJECT_ROOT / ".gdrive_token.json",
]

# In-memory memoization of (parent_id, folder_name) -> (folder_id, webViewLink)
_FOLDER_CACHE: Dict[Tuple[Optional[str], str], Tuple[str, str]] = {}


class DriveAuthError(RuntimeError):
    """Raised when Google Drive credentials are missing, expired, or revoked."""


def clear_folder_cache() -> None:
    """Clears the in-memory Drive folder ID memoization cache."""
    _FOLDER_CACHE.clear()


def escape_drive_query(value: str) -> str:
    """Escapes backslashes then single quotes for Google Drive API q=... expressions."""
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _parse_expiry_utc(raw_expiry: Any) -> Optional[datetime]:
    """Parses an ISO-8601 expiry string into a naive UTC datetime for google-auth."""
    if not raw_expiry:
        return None
    if isinstance(raw_expiry, datetime):
        if raw_expiry.tzinfo is not None:
            return raw_expiry.astimezone(timezone.utc).replace(tzinfo=None)
        return raw_expiry
    if isinstance(raw_expiry, str):
        text = raw_expiry.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(text)
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return dt
        except ValueError:
            return None
    return None


def _get_configured_share_emails() -> List[str]:
    """Reads optional comma-separated TEACHER_SHARE_EMAILS from secrets or env."""
    raw = ""
    try:
        import streamlit as st

        if "TEACHER_SHARE_EMAILS" in st.secrets:
            val = st.secrets["TEACHER_SHARE_EMAILS"]
            if isinstance(val, (list, tuple)):
                return [str(e).strip() for e in val if "@" in str(e)]
            raw = str(val)
    except Exception:
        pass
    if not raw:
        raw = os.environ.get("TEACHER_SHARE_EMAILS", "")
    return [e.strip() for e in raw.split(",") if "@" in e]


def _load_token_data() -> Tuple[Dict[str, Any], Optional[Path]]:
    """Loads Google Drive OAuth token JSON from st.secrets, env vars, or project-local files."""
    try:
        import streamlit as st

        if "GDRIVE_TOKEN_JSON" in st.secrets:
            sec_val = st.secrets["GDRIVE_TOKEN_JSON"]
            if isinstance(sec_val, dict):
                return dict(sec_val), None
            if isinstance(sec_val, str) and sec_val.strip():
                return json.loads(sec_val.strip()), None
    except Exception as e:
        logger.warning(f"Could not read GDRIVE_TOKEN_JSON from st.secrets: {e}")

    env_json = os.environ.get("GDRIVE_TOKEN_JSON", "").strip()
    if env_json:
        try:
            return json.loads(env_json), None
        except Exception as e:
            raise DriveAuthError(f"GDRIVE_TOKEN_JSON environment variable is invalid JSON: {e}") from e

    env_path = os.environ.get("GDRIVE_TOKEN_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8")), p

    for path in LOCAL_TOKEN_PATHS:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8")), path

    raise DriveAuthError(
        "Google Drive credentials are not configured. Set GDRIVE_TOKEN_JSON in Streamlit Secrets "
        "or environment variables to enable Google Drive sync."
    )


def _extract_credentials_from_token_data(token_data: Dict[str, Any]) -> Credentials:
    """
    Normalizes both standard google-auth creds.to_json() format and legacy nested token dicts
    into a Credentials object with proper expiry metadata.
    """
    nested = token_data.get("token")
    if isinstance(nested, str):
        # Standard creds.to_json() stores the access token string in "token"
        try:
            parsed = json.loads(nested)
            if isinstance(parsed, dict):
                nested = parsed
        except ValueError:
            pass

    if isinstance(nested, dict):
        access_token = nested.get("access_token") or nested.get("token")
        refresh_token = nested.get("refresh_token") or token_data.get("refresh_token")
        raw_expiry = nested.get("expiry") or token_data.get("expiry")
    else:
        access_token = (
            (nested if isinstance(nested, str) else None)
            or token_data.get("access_token")
        )
        refresh_token = token_data.get("refresh_token")
        raw_expiry = token_data.get("expiry")

    client_id = token_data.get("client_id")
    client_secret = token_data.get("client_secret")
    token_uri = token_data.get("token_uri") or "https://oauth2.googleapis.com/token"
    scopes = token_data.get("scopes", ["https://www.googleapis.com/auth/drive"])
    if isinstance(scopes, str):
        scopes = [s.strip() for s in scopes.split(",") if s.strip()]

    if not access_token and not refresh_token:
        raise DriveAuthError("Invalid Google Drive token structure: missing access and refresh tokens.")

    return Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri=token_uri,
        client_id=client_id,
        client_secret=client_secret,
        scopes=scopes,
        expiry=_parse_expiry_utc(raw_expiry),
    )


def get_gdrive_service():
    """
    Builds and returns an authenticated Google Drive API v3 service.
    Proactively refreshes expired credentials when expiry is known and raises
    DriveAuthError with an actionable message on failure.
    """
    token_data, token_path = _load_token_data()
    creds = _extract_credentials_from_token_data(token_data)

    if creds.expired or not creds.valid:
        if not creds.refresh_token:
            raise DriveAuthError(
                "Google Drive session expired and no refresh token is available. "
                "Please re-authenticate and update GDRIVE_TOKEN_JSON."
            )
        try:
            creds.refresh(Request())
        except RefreshError as e:
            raise DriveAuthError(
                "Google Drive session expired or was revoked. Please re-authenticate "
                "and update GDRIVE_TOKEN_JSON in Streamlit Secrets."
            ) from e
        except Exception as e:
            raise DriveAuthError(f"Failed to refresh Google Drive credentials: {e}") from e

        clear_folder_cache()

        # Persist refreshed token back to disk if loaded from a local file
        if token_path is not None:
            try:
                if isinstance(token_data.get("token"), dict):
                    token_data["token"]["access_token"] = creds.token
                    if creds.refresh_token:
                        token_data["token"]["refresh_token"] = creds.refresh_token
                    if creds.expiry:
                        token_data["token"]["expiry"] = creds.expiry.isoformat() + "Z"
                else:
                    if "token" in token_data and isinstance(token_data["token"], str):
                        token_data["token"] = creds.token
                    else:
                        token_data["access_token"] = creds.token
                    if creds.refresh_token:
                        token_data["refresh_token"] = creds.refresh_token
                    if creds.expiry:
                        token_data["expiry"] = creds.expiry.isoformat() + "Z"
                token_path.write_text(json.dumps(token_data, indent=2), encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not persist refreshed Drive token to {token_path}: {e}")

    return googleapiclient.discovery.build("drive", "v3", credentials=creds)


def grant_file_permissions(
    service,
    file_id: str,
    role: str = "reader",
    share_public: bool = False,
    additional_email: Optional[str] = None,
) -> Dict[str, bool]:
    """
    Applies least-privilege permissions on a Drive file or folder.
    Public 'anyone' writer grants are never issued. Teacher Answer Keys and folders
    stay private by default, optionally sharing read-only with configured teacher emails.
    """
    status = {"public": False, "user": False}
    safe_role = "reader"  # Never grant public or bulk writer permissions

    if share_public:
        try:
            service.permissions().create(
                fileId=file_id,
                body={"type": "anyone", "role": safe_role},
                fields="id",
            ).execute()
            status["public"] = True
        except Exception as e:
            logger.warning(f"Failed to grant read-only link sharing on {file_id}: {e}")

    emails: List[str] = []
    if additional_email and "@" in additional_email:
        emails.append(additional_email.strip())
    for cfg_email in _get_configured_share_emails():
        if cfg_email not in emails:
            emails.append(cfg_email)

    for email in emails:
        try:
            service.permissions().create(
                fileId=file_id,
                body={"type": "user", "role": safe_role, "emailAddress": email},
                sendNotificationEmail=False,
                fields="id",
            ).execute()
            status["user"] = True
        except Exception as e:
            logger.debug(f"Could not share {file_id} with {email}: {e}")

    return status


def get_or_create_folder(
    service,
    folder_name: str,
    parent_id: Optional[str] = None,
    additional_email: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Finds or creates a folder under parent_id (or 'root' if parent_id is None).
    Memoizes folder IDs in-memory to avoid repeated Drive API round-trips.
    """
    cache_key = (parent_id or "root", folder_name)
    if cache_key in _FOLDER_CACHE:
        return _FOLDER_CACHE[cache_key]

    safe_name = escape_drive_query(folder_name)
    parent_clause = f"'{escape_drive_query(parent_id)}' in parents" if parent_id else "'root' in parents"
    query = (
        f"name = '{safe_name}' and {parent_clause} "
        f"and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    )

    res = service.files().list(q=query, fields="files(id, name, webViewLink)").execute()
    folders = res.get("files", [])

    if folders:
        fid = folders[0]["id"]
        link = folders[0].get("webViewLink", f"https://drive.google.com/drive/folders/{fid}")
        _FOLDER_CACHE[cache_key] = (fid, link)
        return fid, link

    metadata: Dict[str, Any] = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        metadata["parents"] = [parent_id]

    created = service.files().create(body=metadata, fields="id, name, webViewLink").execute()
    folder_id = created["id"]
    folder_link = created.get("webViewLink", f"https://drive.google.com/drive/folders/{folder_id}")

    grant_file_permissions(
        service,
        folder_id,
        role="reader",
        share_public=False,
        additional_email=additional_email,
    )
    _FOLDER_CACHE[cache_key] = (folder_id, folder_link)
    return folder_id, folder_link


def get_target_chapter_folder(
    service,
    chapter_num: int,
    chapter_title: str,
    additional_email: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Ensures #US History Curriculum Materials / Chp XX - [Title]."""
    root_id, _ = get_or_create_folder(service, ROOT_FOLDER_NAME, additional_email=additional_email)
    clean_ch_title = chapter_title.strip()
    chapter_folder_name = f"Chp {chapter_num:02d} - {clean_ch_title}"
    chapter_id, chapter_url = get_or_create_folder(
        service,
        chapter_folder_name,
        parent_id=root_id,
        additional_email=additional_email,
    )
    return chapter_id, f"{ROOT_FOLDER_NAME} > {chapter_folder_name}", chapter_url


def get_target_section_folder(
    service,
    chapter_num: int,
    chapter_title: str,
    section_code: str,
    section_title: str,
    additional_email: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Ensures #US History Curriculum Materials / Chp XX - [Title] / Sec. X.X - [Title]."""
    chapter_id, ch_path, _ = get_target_chapter_folder(
        service,
        chapter_num=chapter_num,
        chapter_title=chapter_title,
        additional_email=additional_email,
    )
    section_folder_name = f"Sec. {section_code} - {section_title.strip()}"
    section_id, section_url = get_or_create_folder(
        service,
        section_folder_name,
        parent_id=chapter_id,
        additional_email=additional_email,
    )
    return section_id, f"{ch_path} > {section_folder_name}", section_url


def upsert_drive_file(
    service,
    folder_id: str,
    filename: str,
    media_bytes: bytes,
    mime_type: str,
    share_public: bool = False,
    additional_email: Optional[str] = None,
    app_properties: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Creates or updates a Drive file in-place using exact-name matching.
    Avoids destructive 'contains' trashing or permanent deletes of sibling files.
    """
    safe_name = escape_drive_query(filename)
    safe_parent = escape_drive_query(folder_id)
    query = f"name = '{safe_name}' and '{safe_parent}' in parents and trashed = false"
    res = service.files().list(q=query, fields="files(id, name, webViewLink)").execute()
    existing = res.get("files", [])

    media = MediaIoBaseUpload(io.BytesIO(media_bytes), mimetype=mime_type, resumable=False)

    if existing:
        file_id = existing[0]["id"]
        update_body: Dict[str, Any] = {}
        if app_properties is not None:
            update_body["appProperties"] = app_properties
        updated = service.files().update(
            fileId=file_id,
            body=update_body if update_body else None,
            media_body=media,
            fields="id, name, webViewLink",
        ).execute()
        file_name = updated.get("name", filename)
        web_link = updated.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view")
    else:
        create_body: Dict[str, Any] = {
            "name": filename,
            "parents": [folder_id],
            "mimeType": mime_type,
        }
        if app_properties is not None:
            create_body["appProperties"] = app_properties
        created = service.files().create(
            body=create_body,
            media_body=media,
            fields="id, name, webViewLink",
        ).execute()
        file_id = created["id"]
        file_name = created.get("name", filename)
        web_link = created.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view")

    grant_file_permissions(
        service,
        file_id,
        role="reader",
        share_public=share_public,
        additional_email=additional_email,
    )

    return {
        "id": file_id,
        "name": file_name,
        "link": web_link,
    }
