"""
High-Fidelity PDF Export & Google Drive Synchronization Engine.
Compiles print-ready vector PDFs from curriculum HTML/CSS layouts via headless Chromium
and uploads them using the locked-down Google Drive client.
"""

from __future__ import annotations

import html as html_lib
import io
import logging
import re
import shutil
import zipfile
from typing import Any, Dict, List, Optional, Tuple

from src.exporters.gdrive_client import (
    ROOT_FOLDER_NAME,
    get_or_create_folder,
    get_target_chapter_folder,
    upsert_drive_file,
)
from src.preview_renderer import COMMON_CSS

logger = logging.getLogger(__name__)

PRINT_PAGE_CSS = """
<style>
@page {
    size: letter;
    margin: 0.45in;
}
@media print {
    body {
        margin: 0;
        padding: 0;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
    }
    .page-break {
        page-break-after: always !important;
        break-after: page !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        display: block !important;
    }
    .ws-container, .ws-exemplar-container {
        page-break-inside: avoid;
        break-inside: avoid;
        box-shadow: none !important;
        margin-bottom: 0.5rem !important;
    }
    .ws-packed-page {
        box-shadow: none !important;
        margin-bottom: 0 !important;
        page-break-inside: avoid !important;
        break-inside: avoid !important;
    }
    .ws-packed-block {
        page-break-inside: avoid !important;
        break-inside: avoid !important;
    }
}
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1e293b;
    margin: 0;
    padding: 0;
    line-height: 1.45;
}
</style>
"""

CHROMIUM_ARGS = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-extensions",
    "--disable-background-networking",
    "--disable-default-apps",
    "--disable-sync",
]

PDF_MARGIN = {"top": "0.45in", "bottom": "0.45in", "left": "0.45in", "right": "0.45in"}
PDF_TIMEOUT_MS = 25000


def _wrap_in_full_html_doc(html_fragment: str, title: str = "Curriculum Document") -> str:
    """Wraps an HTML fragment inside a standalone HTML5 document optimized for PDF rendering."""
    cleaned_fragment = html_fragment or ""

    # Replace explicit data-page-break markers and legacy web divider blocks
    if 'data-page-break="true"' in cleaned_fragment:
        cleaned_fragment = re.sub(
            r'<div[^>]*data-page-break="true"[^>]*>.*?</div>\s*',
            '<div class="page-break"></div>',
            cleaned_fragment,
            flags=re.DOTALL,
        )
    if "Page Break" in cleaned_fragment or "[PAGE_BREAK]" in cleaned_fragment:
        cleaned_fragment = re.sub(
            r'<div style="margin: 2\.5rem 0 2rem 0; border-top: 2px dashed #cbd5e1; text-align: center;">.*?Page Break.*?</div>\n*',
            '<div class="page-break"></div>',
            cleaned_fragment,
            flags=re.DOTALL,
        )
        cleaned_fragment = cleaned_fragment.replace("[PAGE_BREAK]", '<div class="page-break"></div>')

    # Avoid double-injecting COMMON_CSS if the fragment already includes it (e.g., half-sheet HTML)
    include_common_css = ".ws-container" not in cleaned_fragment or "<style>" not in cleaned_fragment
    common_block = COMMON_CSS if include_common_css else ""
    safe_title = html_lib.escape(title or "Curriculum Document", quote=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>{safe_title}</title>
    {common_block}
    {PRINT_PAGE_CSS}
</head>
<body>
{cleaned_fragment}
</body>
</html>"""


def _launch_chromium(playwright):
    """
    Launches headless Chromium checking system-installed Chromium first (Streamlit Cloud / Linux),
    then falling back to Playwright's bundled Chromium. Never runs playwright install at request time.
    """
    launch_err: Optional[Exception] = None
    sys_chrome = (
        shutil.which("chromium")
        or shutil.which("chromium-browser")
        or shutil.which("google-chrome")
    )
    if sys_chrome:
        try:
            return playwright.chromium.launch(
                executable_path=sys_chrome,
                args=CHROMIUM_ARGS,
                headless=True,
                timeout=PDF_TIMEOUT_MS,
            )
        except Exception as e:
            launch_err = e
            logger.info(f"System chromium launch failed ({sys_chrome}): {e}")

    try:
        return playwright.chromium.launch(
            args=CHROMIUM_ARGS,
            headless=True,
            timeout=PDF_TIMEOUT_MS,
        )
    except Exception as e:
        launch_err = e
        logger.info(f"Playwright bundled chromium launch failed: {e}")

    raise RuntimeError(
        f"Could not launch Chromium for PDF generation on this host: {launch_err}"
    )


def _render_html_list_to_pdfs(docs: List[Tuple[str, str]]) -> List[bytes]:
    """Compiles one or more (html_fragment, title) pairs in a single Chromium session."""
    from playwright.sync_api import sync_playwright

    wrapped_docs = [_wrap_in_full_html_doc(frag, title=title) for frag, title in docs]
    outputs: List[bytes] = []

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        try:
            for full_html in wrapped_docs:
                page = browser.new_page()
                try:
                    page.set_default_timeout(PDF_TIMEOUT_MS)
                    page.set_content(full_html, wait_until="load", timeout=PDF_TIMEOUT_MS)
                    pdf_bytes = page.pdf(
                        format="Letter",
                        print_background=True,
                        margin=PDF_MARGIN,
                        prefer_css_page_size=True,
                    )
                    outputs.append(pdf_bytes)
                finally:
                    page.close()
        finally:
            browser.close()

    return outputs


def compile_both_pdfs(
    html1: str,
    title1: str,
    html2: str,
    title2: str,
) -> Tuple[bytes, bytes]:
    """Compiles both student and teacher PDFs in a single Chromium session."""
    pdfs = _render_html_list_to_pdfs([(html1, title1), (html2, title2)])
    return pdfs[0], pdfs[1]


def html_to_pdf_bytes(html_content: str, title: str = "Curriculum Document") -> bytes:
    """Compiles styled HTML/CSS into a letter-size, print-ready PDF binary."""
    return _render_html_list_to_pdfs([(html_content, title)])[0]


def create_pdf_bundle_zip(files_dict: Dict[str, bytes]) -> bytes:
    """Packages multiple PDF files into an in-memory ZIP archive."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename, data in files_dict.items():
            clean_name = filename if filename.endswith(".pdf") else f"{filename}.pdf"
            zf.writestr(clean_name, data)
    return zip_buffer.getvalue()


def get_target_multi_section_folder(
    service,
    chapter_num: int,
    chapter_title: str,
    additional_email: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Resolves #US History Curriculum Materials / Chp XX - [Title] / Multi-Section Packets."""
    ch_id, ch_path, _ = get_target_chapter_folder(
        service,
        chapter_num=chapter_num,
        chapter_title=chapter_title,
        additional_email=additional_email,
    )
    folder_name = "Multi-Section Packets"
    folder_id, folder_url = get_or_create_folder(
        service,
        folder_name,
        parent_id=ch_id,
        additional_email=additional_email,
    )
    return folder_id, f"{ch_path} > {folder_name}", folder_url


def get_target_custom_units_folder(
    service,
    additional_email: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Resolves #US History Curriculum Materials / Custom Multi-Chapter Units."""
    root_id, _ = get_or_create_folder(service, ROOT_FOLDER_NAME, additional_email=additional_email)
    folder_name = "Custom Multi-Chapter Units"
    folder_id, folder_url = get_or_create_folder(
        service,
        folder_name,
        parent_id=root_id,
        additional_email=additional_email,
    )
    return folder_id, f"{ROOT_FOLDER_NAME} > {folder_name}", folder_url


def upload_pdf_to_google_drive(
    service,
    pdf_bytes: bytes,
    filename: str,
    parent_folder_id: str,
    replace_existing: bool = True,
    additional_email: Optional[str] = None,
    share_public: bool = False,
) -> Dict[str, Any]:
    """Uploads or updates a PDF in Google Drive with least-privilege permissions."""
    clean_filename = filename if filename.endswith(".pdf") else f"{filename}.pdf"
    return upsert_drive_file(
        service,
        folder_id=parent_folder_id,
        filename=clean_filename,
        media_bytes=pdf_bytes,
        mime_type="application/pdf",
        share_public=share_public,
        additional_email=additional_email,
    )


def upload_packet_bundle_to_google_drive(
    service,
    student_pdf_bytes: bytes,
    student_filename: str,
    teacher_pdf_bytes: bytes,
    teacher_filename: str,
    parent_folder_id: str,
    folder_path_display: str,
    additional_email: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Uploads both the student packet and teacher answer key together into Drive.
    Teacher Answer Keys remain strictly private (share_public=False).
    """
    student_res = upload_pdf_to_google_drive(
        service,
        student_pdf_bytes,
        student_filename,
        parent_folder_id,
        replace_existing=True,
        additional_email=additional_email,
        share_public=False,
    )
    teacher_res = upload_pdf_to_google_drive(
        service,
        teacher_pdf_bytes,
        teacher_filename,
        parent_folder_id,
        replace_existing=True,
        additional_email=additional_email,
        share_public=False,
    )
    return {
        "student": student_res,
        "teacher": teacher_res,
        "folder_path": folder_path_display,
    }
