"""Renderer, guardrails, PDF wrapper, and Google Drive client tests."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from src.exporters.gdrive_client import (
    DriveAuthError,
    _extract_credentials_from_token_data,
    grant_file_permissions,
)
from src.exporters.pdf_exporter import _wrap_in_full_html_doc
from src.preview_renderer import format_booklet_for_web, format_half_sheet_2up
from src.rendering.guardrails import sanitize_export_text


def test_left_right_header_parity_with_empty_and_double_breaks():
    raw = (
        "[PAGE_BREAK]\n\n[PAGE_BREAK]\n"
        "## Section 1.1: Page One\nContent 1\n"
        "[PAGE_BREAK]\n"
        "## Section 1.2: Page Two\nContent 2"
    )
    html = format_booklet_for_web(raw)
    # Page 1 (left page) must get Name/Date/Period; Page 2 (right page) must not.
    assert html.count("Name:") == 1
    assert html.count("Period:") == 1
    assert "Page One" in html
    assert "Page Two" in html


def test_spanish_header_uses_periodo():
    raw = "## Sección 1.1: Página Uno\nContenido de prueba"
    html = format_booklet_for_web(raw)
    assert "Período:" in html
    assert "Nombre:" in html


def test_half_sheet_dedent_no_pre_code():
    indented_html = "    <div class='page-card'>\n        <p>Sample worksheet</p>\n    </div>"
    wrapped = format_half_sheet_2up(indented_html)
    assert "<pre><code>" not in wrapped
    assert "Sample worksheet" in wrapped


def test_dual_perspectives_renders_side_by_side_tinted_cards():
    raw = (
        "## Section 3.3: Shot Heard Round the World (Textbook pp. 198–199)\n\n"
        "> **Strategy Focus:** Text Structure: Competing Perspectives / Compare & Contrast\n\n"
        "**Directions:** Compare the two perspectives.\n"
        "[DUAL_PERSPECTIVES_START]\n"
        "[SIDE_A_LABEL: SIDE A: Major John Pitcairn & British Forces]\n"
        "[SIDE_A_SUBTITLE: Core Position, Actions & Text Evidence (pp. 198–199)]\n"
        "[SIDE_A_LINES: 4]\n"
        "[SIDE_B_LABEL: SIDE B: Massachusetts Militiamen & Patriots]\n"
        "[SIDE_B_SUBTITLE: Core Position, Actions & Text Evidence (pp. 198–199)]\n"
        "[SIDE_B_STARTER: About 70 armed militiamen met the British...]\n"
        "[SIDE_B_LINES: 3]\n"
        "[DUAL_PERSPECTIVES_END]\n\n"
        "[GRADE_BOX: Sec 3.3   _____/100]"
    )
    html = format_booklet_for_web(raw)
    assert 'class="ws-dual-grid"' in html
    assert 'class="ws-dual-card ws-dual-side-a"' in html
    assert 'class="ws-dual-card ws-dual-side-b"' in html
    assert 'class="ws-dotted-line"' in html
    assert 'class="ws-dual-starter"' in html
    assert "Major John Pitcairn &amp; British Forces" in html
    assert "Massachusetts Militiamen &amp; Patriots" in html
    assert "[DUAL_PERSPECTIVES_" not in html
    assert "[SIDE_A_" not in html
    assert "[SIDE_B_" not in html
    half = format_half_sheet_2up(html)
    assert "<pre><code>" not in half
    assert 'class="ws-dual-grid"' in half


def test_sanitize_export_text_strips_artifacts():
    dirty = r"Hello $\rightarrow$ <b>world</b> <!-- hidden --> {var} $x$\U0001F600"
    dirty = "Hello $\\rightarrow$ <b>world</b> <!-- hidden --> {var} $x$\U0001F600"
    clean = sanitize_export_text(dirty)
    assert "<!--" not in clean
    assert "<b>" not in clean
    assert "{var}" not in clean
    assert "$" not in clean
    assert "\U0001F600" not in clean
    assert "Hello → world" in clean


def test_wrap_in_full_html_doc_escapes_title_and_strips_page_breaks():
    frag = '<div class="booklet-page" data-page-break="true">P1</div>'
    doc = _wrap_in_full_html_doc(frag, title='<script>alert("xss")</script>')
    assert "<script>alert" not in doc
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in doc
    assert 'data-page-break="true"' not in doc


def test_extract_credentials_parses_expiry():
    token_data = {
        "token": "ya29.test",
        "refresh_token": "1//test",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "cid",
        "client_secret": "csec",
        "scopes": ["https://www.googleapis.com/auth/drive.file"],
        "expiry": "2030-01-01T00:00:00Z",
    }
    creds = _extract_credentials_from_token_data(token_data)
    assert creds.token == "ya29.test"
    assert isinstance(creds.expiry, datetime)
    # google-auth stores naive UTC internally
    expected = datetime(2030, 1, 1, 0, 0, 0, tzinfo=timezone.utc).replace(tzinfo=None)
    assert creds.expiry == expected


def test_extract_credentials_raises_on_invalid_payload():
    with pytest.raises(DriveAuthError):
        _extract_credentials_from_token_data({})


def test_grant_file_permissions_never_grants_anyone_writer():
    service = MagicMock()
    create_mock = service.permissions.return_value.create
    create_mock.return_value.execute.return_value = {}

    grant_file_permissions(service, "file123", role="writer", share_public=False, additional_email="teacher@school.org")
    calls = create_mock.call_args_list
    assert len(calls) == 1
    body = calls[0].kwargs["body"]
    assert body["type"] == "user"
    assert body["emailAddress"] == "teacher@school.org"
    assert body["role"] == "reader"

    # Even if share_public=True is requested, role must never be writer for anyone
    create_mock.reset_mock()
    grant_file_permissions(service, "file123", role="writer", share_public=True)
    for c in create_mock.call_args_list:
        b = c.kwargs["body"]
        assert not (b.get("type") == "anyone" and b.get("role") == "writer")
