#!/usr/bin/env python3
"""
Comprehensive Code & Syntax Leak Audit Script.
Scans document generators, strategy templates, UI components, and export pipelines
for leaking LaTeX syntax, raw tokens, unrendered HTML, and markdown indented code block traps.
"""

import re
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple

FORBIDDEN_DOCUMENT_PATTERNS: List[Tuple[str, str]] = [
    (r'\$[\\a-zA-Z0-9_\{\}\s\^\-\+\*]+\$', "LaTeX Math Block ($...$)"),
    (r'\\[a-zA-Z]+', "Backslash Escape / Command (e.g. \\rightarrow)"),
    (r'\[(ADMIN_STANDARDS|GRADE_BOX|VOCAB_BOX|CENTER_HEADING|PACKED_PAGE_META|PACKED_BLOCK_START|PACKED_BLOCK_END|DUAL_PERSPECTIVES_START|DUAL_PERSPECTIVES_END|SIDE_A_LABEL|SIDE_A_SUBTITLE|SIDE_A_STARTER|SIDE_A_LINES|SIDE_B_LABEL|SIDE_B_SUBTITLE|SIDE_B_STARTER|SIDE_B_LINES)\b', "Unprocessed Internal Token"),
    (r'\[PAGE_BREAK\]', "Unprocessed [PAGE_BREAK] Token"),
    (r'<(?!br\s*/?>)[a-zA-Z/][^>]*>', "Raw HTML Tag (non-<br>) in Markdown"),
    (r'\{[a-zA-Z0-9_\[\]\'"]+\}', "Unresolved Python Template Variable"),
    (r'\bNone\b', "Literal 'None' Object Leak"),
    (r'\bnull\b', "Literal 'null' Token Leak"),
]

FORBIDDEN_RAW_MARKDOWN_PATTERNS: List[Tuple[str, str]] = [
    (r'\$[\\a-zA-Z0-9_\{\}\s\^\-\+\*]+\$', "LaTeX Math Block ($...$)"),
    (r'\\[a-zA-Z]+', "Backslash Escape / Command (e.g. \\rightarrow)"),
    (r'\{[a-zA-Z0-9_\[\]\'"]+\}', "Unresolved Python Template Variable"),
    (r'\bNone\b', "Literal 'None' Object Leak"),
    (r'\bnull\b', "Literal 'null' Token Leak"),
]

def audit_raw_markdown_text(text: str, source_name: str = "Raw Markdown") -> List[Dict[str, Any]]:
    """Scans intermediate generator markdown for leaking code, math, template variables, or literal None/null values."""
    violations = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        for pattern, label in FORBIDDEN_RAW_MARKDOWN_PATTERNS:
            matches = re.findall(pattern, line)
            if matches:
                violations.append({
                    "source": source_name,
                    "line_number": idx,
                    "label": label,
                    "matches": matches,
                    "snippet": line.strip()[:100],
                })
    return violations

def audit_document_text(text: str, source_name: str = "Document") -> List[Dict[str, Any]]:
    """Scans student/teacher markdown text for any leaking code, math syntax, or unprocessed tokens."""
    violations = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        for pattern, label in FORBIDDEN_DOCUMENT_PATTERNS:
            matches = re.findall(pattern, line)
            if matches:
                violations.append({
                    "source": source_name,
                    "line_number": idx,
                    "label": label,
                    "matches": matches,
                    "snippet": line.strip()[:100],
                })
    return violations

def audit_ui_html_string(html_str: str, source_name: str = "UI Component") -> List[Dict[str, Any]]:
    """
    Scans UI HTML strings intended for st.markdown(..., unsafe_allow_html=True)
    to detect lines with 4+ leading spaces that trigger CommonMark indented code blocks.
    """
    violations = []
    lines = html_str.splitlines()
    for idx, line in enumerate(lines, 1):
        # Line with 4+ spaces that contains HTML tags
        if line.startswith("    ") and ("<" in line or ">" in line):
            violations.append({
                "source": source_name,
                "line_number": idx,
                "label": "Markdown Indented Code Block Trap (4+ leading spaces on HTML line)",
                "matches": [line[:30]],
                "snippet": line.strip()[:100],
            })
        # Check for blank lines with trailing spaces
        if line != "" and line.isspace() and len(line) >= 4:
            violations.append({
                "source": source_name,
                "line_number": idx,
                "label": "Whitespace-only line with 4+ spaces (triggers code block on subsequent lines)",
                "matches": [f"{len(line)} spaces"],
                "snippet": "<blank line with spaces>",
            })

    # Check for block-splitting trap: <a> wrapping <div>
    if re.search(r"<a\b[^>]*>(?:(?!</a>).)*?<div\b", html_str, re.DOTALL | re.IGNORECASE):
        violations.append({
            "source": source_name,
            "line_number": 1,
            "label": "Anchor Tag Splitting Trap (<a> tag wrapping block-level <div>)",
            "matches": ["<a>...<div>"],
            "snippet": html_str.strip()[:100],
        })

    return violations

def run_workspace_audit() -> bool:
    """Runs a full audit across the current workspace."""
    import os
    if os.getcwd() not in sys.path:
        sys.path.insert(0, os.getcwd())
    violations = []

    try:
        from src.strategy_thumbnails import ALL_STRATEGY_TILES
        for t in ALL_STRATEGY_TILES:
            v = audit_ui_html_string(t.get("thumbnail_svg", ""), f"Strategy Thumbnail: {t.get('code')}")
            violations.extend(v)
    except Exception as ex:
        violations.append({
            "source": "Imports",
            "line_number": 1,
            "label": "Failed to import ALL_STRATEGY_TILES",
            "matches": [str(ex)],
            "snippet": str(ex),
        })

    # 2. Audit UI code in app.py and src/ui/ for indented st.markdown blocks or unescaped raw HTML
    ui_files = [Path("app.py")] + sorted(Path("src/ui").rglob("*.py")) if Path("src/ui").exists() else [Path("app.py")]
    allowed_raw_html_files = {"styles.py", "auth.py", "components.py"}
    for ui_path in ui_files:
        if not ui_path.exists():
            continue
        ui_text = ui_path.read_text(encoding="utf-8")
        fstring_matches = re.finditer(r'st\.markdown\(\s*f?"""(.*?)"""\s*,\s*unsafe_allow_html=True\)', ui_text, re.DOTALL)
        for m in fstring_matches:
            block = m.group(1)
            v = audit_ui_html_string(block, f"{ui_path.as_posix()} st.markdown block")
            violations.extend(v)
        if ui_path.name not in allowed_raw_html_files:
            raw_calls = re.findall(r"st\.markdown\([^)]*unsafe_allow_html\s*=\s*True", ui_text)
            if raw_calls:
                violations.append({
                    "source": ui_path.as_posix(),
                    "line_number": 1,
                    "label": "Raw st.markdown(..., unsafe_allow_html=True) outside styles/auth/components",
                    "matches": raw_calls[:3],
                    "snippet": raw_calls[0][:80],
                })

    # 3. Audit Generated Handouts, Exemplars & HTML Web/PDF Rendering Pipeline
    try:
        from src.strategy_thumbnails import ALL_STRATEGY_TILES
        from src.packet_builder import build_standalone_strategy_handout, build_custom_modular_packet
        from src.preview_renderer import format_booklet_for_web, format_half_sheet_2up

        sec_meta = {
            "chapter_num": 5,
            "section_code": "1.1",
            "title": "Limits on Freedom",
            "printed_pages": "140-142",
            "start_page": 140,
            "end_page": 142,
            "printed_main_idea": "After the French and Indian War, Britain faced huge debts and began taxing the colonies to pay for their defense.",
            "official_vocab": [{"word": "Boycott", "definition": "Refusal to buy certain goods as a form of protest"}],
            "md_file": "output/markdown/Ch05_Sec1.1_Limits_on_Freedom.md",
        }
        md_text = Path(sec_meta["md_file"]).read_text(encoding="utf-8") if Path(sec_meta["md_file"]).exists() else ""
        category_map = {
            "Central Idea": "central_idea",
            "Anti-Copycat": "anti_copycat",
            "Active Reading": "reading_organizer",
            "The Writing Revolution": "twr",
            "Writing (TWR)": "twr",
            "Vocabulary": "vocab",
            "Assessment": "assessment",
        }

        for tile in ALL_STRATEGY_TILES:
            cat = category_map.get(tile.get("category", ""), "central_idea")
            code = tile.get("code")
            for lang in ("en", "es"):
                handouts = build_standalone_strategy_handout(sec_meta, cat, code, markdown_text=md_text, lang=lang)

                for key in ["student_standard_md", "student_scaffolded_md", "exemplar_md"]:
                    raw_md = handouts.get(key, "")
                    if not raw_md:
                        continue

                    # Audit raw markdown document text
                    v_doc = audit_raw_markdown_text(raw_md, f"Strategy {code} ({lang}) [{key}]")
                    violations.extend(v_doc)

                    # Audit rendered web/PDF HTML
                    html = format_booklet_for_web(raw_md)
                    html_no_style = re.sub(r"<style>.*?</style>", "", html, flags=re.DOTALL)

                    # Check for raw bold asterisks leaking into HTML/PDF
                    raw_bolds = re.findall(r"\*\*[^*]+\*\*", html_no_style)
                    if raw_bolds:
                        violations.append({
                            "source": f"Rendered HTML ({code} {lang} {key})",
                            "line_number": 1,
                            "label": "Raw Markdown Bold Asterisks Leaked into Rendered HTML/PDF",
                            "matches": raw_bolds[:3],
                            "snippet": raw_bolds[0][:80],
                        })

                    # Check for raw italic asterisks leaking into HTML/PDF
                    no_tags = re.sub(r"<[^>]+>", "", html_no_style)
                    raw_italics = re.findall(r"(?<!\*)\*[^*\n]+\*(?!\*)", no_tags)
                    if raw_italics:
                        violations.append({
                            "source": f"Rendered HTML ({code} {lang} {key})",
                            "line_number": 1,
                            "label": "Raw Markdown Italic Asterisks Leaked into Rendered HTML/PDF",
                            "matches": raw_italics[:3],
                            "snippet": raw_italics[0][:80],
                        })

                    # Check for unprocessed internal tokens
                    token_matches = re.findall(
                        r"\[(?:ADMIN_STANDARDS|GRADE_BOX|VOCAB_BOX|CENTER_HEADING|PAGE_BREAK|PACKED_[A-Z_]+|DUAL_PERSPECTIVES_[A-Z_]+|SIDE_[AB]_[A-Z_]+)(?::|\])",
                        html_no_style,
                    )
                    if token_matches:
                        violations.append({
                            "source": f"Rendered HTML ({code} {lang} {key})",
                            "line_number": 1,
                            "label": "Unprocessed Internal Token Leaked into Rendered HTML/PDF",
                            "matches": token_matches,
                            "snippet": f"Unprocessed token: {token_matches[0]}",
                        })

                    # Audit half-sheet 2-up wrapper for unintended <pre><code>
                    half_html = format_half_sheet_2up(html)
                    if "<pre><code>" in half_html:
                        violations.append({
                            "source": f"Half-Sheet 2-Up ({code} {lang} {key})",
                            "line_number": 1,
                            "label": "Half-Sheet HTML triggered CommonMark <pre><code> block",
                            "matches": ["<pre><code>"],
                            "snippet": "<pre><code> found in format_half_sheet_2up output",
                        })

        # Audit packed spread assembly
        packed_pages = [
            {"section_meta": sec_meta, "strategy_category": "central_idea", "strategy_code": "ci_01", "markdown_text": md_text, "edition": "student_standard"},
            {"section_meta": sec_meta, "strategy_category": "twr", "strategy_code": "twr_01", "markdown_text": md_text, "edition": "student_standard"},
        ]
        packed_res = build_custom_modular_packet(packed_pages, include_cover=True, lang="es")
        packed_html = format_booklet_for_web(packed_res.get("booklet_md", ""))
        packed_no_style = re.sub(r"<style>.*?</style>", "", packed_html, flags=re.DOTALL)
        packed_tokens = re.findall(r"\[(?:PAGE_BREAK|PACKED_[A-Z_]+)\]", packed_no_style)
        if packed_tokens:
            violations.append({
                "source": "Packed Spread (es)",
                "line_number": 1,
                "label": "Unprocessed Packed/PageBreak Token",
                "matches": packed_tokens,
                "snippet": packed_tokens[0],
            })

    except Exception as ex:
        violations.append({
            "source": "Strategy Rendering Pipeline",
            "line_number": 1,
            "label": "Pipeline Execution Failed",
            "matches": [str(ex)],
            "snippet": str(ex),
        })

    if violations:
        print(f"FAILED: {len(violations)} code leak violations found:")
        for v in violations:
            print(f"  - [{v['source']} Line {v['line_number']}] {v['label']}: {v['snippet']}")
        return False
    else:
        print("PASSED: Zero code leaks, zero unrendered tokens, and zero markdown code block traps detected!")
        return True

if __name__ == "__main__":
    success = run_workspace_audit()
    sys.exit(0 if success else 1)
