"""
Aesthetic guardrails, export text sanitization, and page-budget compaction.
Implements RULES.md §3.3 sanitization and layout-unit budget enforcement.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

SOLID_LINE = "____________________________________________________________________"
DOTTED_LINE = "........................................................................"

_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0000FE00-\U0000FE0F"
    "\U0000200D"
    "]+",
    flags=re.UNICODE,
)


def sanitize_export_text(raw_text: str) -> str:
    """
    Canonical scrubber applied to curriculum markdown and export text (RULES.md §3.3):
    - Strips emojis and variation selectors
    - Converts LaTeX arrows to Unicode arrows and strips stray '$' math delimiters
    - Strips leaked raw HTML tags (preserving '<br>' inside table cells)
    - Strips leaked '{variable}' template placeholders
    """
    if not raw_text:
        return ""
    text = _EMOJI_PATTERN.sub("", raw_text)
    text = text.replace(r"$\rightarrow$", "→").replace(r"\rightarrow", "→")
    text = text.replace(r"$\leftarrow$", "←").replace(r"\leftarrow", "←")
    text = text.replace("$", "")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"</?(?:mark|p|div|span|b|i)\b[^>]*>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}", "", text)
    return text.strip()


def sanitize_aesthetics(md_text: str) -> str:
    """Backwards-compatible alias for sanitize_export_text."""
    return sanitize_export_text(md_text)


def enforce_page_budget_guardrail(markdown_page: str, target_pages: int = 1) -> Tuple[str, Dict[str, Any]]:
    """
    Calculates the vertical layout cost of a student worksheet page (in layout units,
    where 1 full 8.5x11 page with 0.85" margins holds ~28 layout units) and compacts
    redundant blank writing lines if it exceeds the target page budget.
    """
    max_units = 28 * target_pages
    lines = markdown_page.splitlines()

    def compute_units(line_list: List[str]) -> float:
        total = 0.0
        in_dual = False
        for ln in line_list:
            s = ln.strip()
            if not s or s == "[PAGE_BREAK]":
                continue
            if s.startswith("[GRADE_BOX:") or s.startswith("[PACKED_PAGE_META:"):
                continue
            if s == "[DUAL_PERSPECTIVES_START]":
                in_dual = True
                total += 2.2
                continue
            if s == "[DUAL_PERSPECTIVES_END]":
                in_dual = False
                continue
            if in_dual:
                m_lines = re.match(r"^\[SIDE_A_LINES:\s*(\d+)\]$", s)
                if m_lines:
                    total += int(m_lines.group(1)) * 1.4
                continue
            if s.startswith("#"):
                total += 1.6
            elif s.startswith("|") and s.endswith("|"):
                if not re.match(r"^\|\s*:?-+", s):
                    # Count <br> breaks inside cells so tall tables are measured accurately
                    br_count = len(re.findall(r"<br\s*/?>", s, flags=re.IGNORECASE))
                    total += 1.7 + (br_count * 0.55)
            elif re.match(r"^[\._]{15,}$", s):
                total += 1.35
            else:
                total += max(1.0, len(s) / 95.0)
        return total

    initial_units = compute_units(lines)
    was_compacted = False

    if initial_units > max_units:
        compacted: List[str] = []
        consecutive_lines = 0
        for ln in lines:
            if re.match(r"^\s*[\._]{15,}\s*$", ln):
                consecutive_lines += 1
                if consecutive_lines <= (1 if target_pages == 1 else 2):
                    compacted.append(ln)
                    continue
                was_compacted = True
                continue
            consecutive_lines = 0
            compacted.append(ln)
        lines = compacted

    final_units = compute_units(lines)
    return "\n".join(lines), {
        "target_pages": target_pages,
        "initial_layout_units": round(initial_units, 1),
        "final_layout_units": round(final_units, 1),
        "max_budget_units": max_units,
        "was_auto_compacted": was_compacted,
        "fits_cleanly": final_units <= (max_units + 1.5),
    }
