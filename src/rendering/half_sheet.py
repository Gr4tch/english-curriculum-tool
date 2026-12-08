"""2-Up Half-Sheet HTML formatter with CommonMark-safe dedented output."""

from __future__ import annotations

import re

from src.rendering.styles import COMMON_CSS, HALF_SHEET_CSS


def format_half_sheet_2up(handout_html: str) -> str:
    """
    Transforms a single-page strategy worksheet HTML into a 2-Up Half-Sheet
    letter page (2 identical copies separated by a dashed cutting line).
    Zero leading indentation is emitted to prevent CommonMark <pre><code> traps.
    """
    if not handout_html:
        return ""

    body = re.sub(r"^\s*<style>.*?</style>\s*", "", handout_html, flags=re.DOTALL)
    compact_body = body.replace('class="ws-container"', 'class="ws-container ws-half-sheet"')
    compact_body = compact_body.replace('class="ws-exemplar-container"', 'class="ws-exemplar-container ws-half-sheet"')

    raw = (
        f"{COMMON_CSS}\n{HALF_SHEET_CSS}\n"
        f'<div class="half-sheet-page-wrapper">\n'
        f'<div class="half-sheet-item">\n{compact_body}\n</div>\n'
        f'<div class="half-sheet-cut-divider"></div>\n'
        f'<div class="half-sheet-item">\n{compact_body}\n</div>\n'
        f"</div>"
    )
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())
