"""
Markdown-to-HTML renderer for student booklets, packed spreads, and teacher exemplars.
Enforces RULES.md §1.4 (Left-Page-only headers, zero pill leakage) and §3.1/§3.3 sanitization.
"""

from __future__ import annotations

import html as html_lib
import re
from typing import List

from src.rendering.guardrails import sanitize_export_text
from src.rendering.styles import COMMON_CSS


def _replace_inline_blanks(text: str) -> str:
    """Replaces inline underscore/dot runs with proportionally sized fill-in blanks."""
    def _rep_underscores(m):
        n = len(m.group(0))
        if n >= 49:
            cls = "ws-inline-blank ws-inline-blank-xl"
        elif n >= 31:
            cls = "ws-inline-blank ws-inline-blank-lg"
        elif n >= 23:
            cls = "ws-inline-blank ws-inline-blank-md"
        elif n >= 16:
            cls = "ws-inline-blank ws-inline-blank-sm"
        else:
            cls = "ws-inline-blank"
        return f'<span class="{cls}">&nbsp;</span>'

    def _rep_dots(m):
        n = len(m.group(0))
        w = min(280, max(110, n * 4))
        return f'<span class="ws-inline-dotted" style="width: {w}px;">&nbsp;</span>'

    text = re.sub(r"\.{8,}", _rep_dots, text)
    text = re.sub(r"_{6,}", _rep_underscores, text)
    return text


def _visible_text_len(md_fragment: str) -> int:
    """Estimates visible character length of a markdown/HTML fragment without markup."""
    plain = re.sub(r"<[^>]+>", "", md_fragment)
    plain = re.sub(r"[*_`]+", "", plain)
    return len(plain.strip())


def _apply_inline_md(text: str) -> str:
    """Converts **bold** and *italic* on plain/inline markdown safely before HTML wrapping."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", text)
    return text


def _apply_inline_md_to_html_text_nodes(html_str: str) -> str:
    """Applies inline **bold** / *italic* only to text nodes outside <...> HTML tags."""
    parts = re.split(r"(<[^>]+>)", html_str)
    for i in range(0, len(parts), 2):
        if parts[i]:
            parts[i] = _apply_inline_md(parts[i])
    return "".join(parts)


def _split_md_table_row(row_line: str) -> List[str]:
    """Splits a markdown table row on unescaped '|' delimiters."""
    inner = row_line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|") and not inner.endswith(r"\|"):
        inner = inner[:-1]
    cells = re.split(r"(?<!\\)\|", inner)
    return [c.replace(r"\|", "|").strip() for c in cells]


def _format_table_cell_html(cell_md: str) -> str:
    """Formats a single markdown table cell into clean HTML with full-width writing lines."""
    sublines = re.split(r"<br\s*/?>", cell_md, flags=re.IGNORECASE)
    parts = []

    for raw_s in sublines:
        s = raw_s.strip()
        if not s:
            continue

        s_clean = re.sub(r"([_\.]{6,})\.\s*$", r"\1", s)

        if re.match(r"^_{6,}$", s_clean):
            parts.append((True, '<div class="ws-solid-line"></div>'))
            continue

        if re.match(r"^\.{6,}$", s_clean):
            parts.append((True, '<div class="ws-dotted-line"></div>'))
            continue

        end_m = re.match(r"^(.*\S)\s+(_{12,}|\.{10,})\s*$", s_clean)
        if end_m:
            prefix = _apply_inline_md(end_m.group(1).strip())
            line_tok = end_m.group(2)
            is_dotted = line_tok.startswith(".")
            vis_len = _visible_text_len(prefix)
            if vis_len <= 28:
                fill_cls = "ws-fill-dotted" if is_dotted else "ws-fill-solid"
                parts.append((
                    True,
                    f'<div class="ws-prompt-fill-row"><span class="ws-prompt-fill-label">{prefix}</span><span class="{fill_cls}"></span></div>',
                ))
            else:
                line_cls = "ws-dotted-line" if is_dotted else "ws-solid-line"
                parts.append((False, prefix))
                parts.append((True, f'<div class="{line_cls}"></div>'))
            continue

        parts.append((False, _apply_inline_md(_replace_inline_blanks(s))))

    if not parts:
        return ""

    out = []
    for i, (is_blk, frag) in enumerate(parts):
        if i > 0 and not is_blk and not parts[i - 1][0]:
            out.append("<br>")
        out.append(frag)
    return "".join(out)


def _infer_table_col_widths(headers: List[str]) -> List[str]:
    """Returns balanced percentage column widths for standard curriculum tables."""
    num_cols = len(headers)
    if num_cols <= 1:
        return ["100%"] * num_cols

    joined_hdr = " ".join(headers).lower()
    if num_cols == 2:
        if any(k in joined_hdr for k in ("step", "paso", "perspective", "perspectiva", "section studied", "standard")):
            return ["36%", "64%"]
        return ["50%", "50%"]
    if num_cols == 3:
        if any(k in joined_hdr for k in ("stamp", "sello", "study guide", "guía de estudio")):
            return ["28%", "54%", "18%"]
        if any(k in joined_hdr for k in ("key term", "término clave", "definition", "definición")):
            return ["24%", "44%", "32%"]
        if any(k in joined_hdr for k in ("section", "sección", "subheading", "subtítulo")):
            return ["24%", "38%", "38%"]
        return ["33%", "34%", "33%"]
    if num_cols == 4:
        return ["15%", "40%", "23%", "22%"]
    pct = f"{round(100 / num_cols, 1)}%"
    return [pct] * num_cols


def _convert_md_table_to_html(md: str) -> str:
    """Converts markdown tables into styled .ws-table HTML."""
    table_pattern = re.compile(r"((?:^\|[^\n]+\|(?:[ \t]*\r?\n|$))+)", re.MULTILINE)

    def _rep_table(match):
        raw_table = match.group(1).strip()
        lines = [line.strip() for line in raw_table.splitlines() if line.strip()]
        if len(lines) < 2:
            return raw_table

        header_line = lines[0]
        sep_line = lines[1]
        if not re.match(r"^\|[\s\:\-\|]+\|$", sep_line):
            return raw_table

        headers = _split_md_table_row(header_line)
        col_widths = _infer_table_col_widths(headers)
        th_html = "".join(
            f'<th style="width: {col_widths[i] if i < len(col_widths) else "auto"};">{_apply_inline_md(h)}</th>'
            for i, h in enumerate(headers)
        )

        rows_html = []
        for row_line in lines[2:]:
            cells = _split_md_table_row(row_line)
            while len(cells) < len(headers):
                cells.append("")
            td_html = "".join(f"<td>{_format_table_cell_html(c)}</td>" for c in cells[:len(headers)])
            rows_html.append(f"<tr>{td_html}</tr>")

        tbody_content = "".join(rows_html)
        return f'<table class="ws-table"><thead><tr>{th_html}</tr></thead><tbody>{tbody_content}</tbody></table>\n'

    return table_pattern.sub(_rep_table, md)


def _convert_dual_perspectives_to_html(md: str) -> str:
    """Converts [DUAL_PERSPECTIVES_START]...[DUAL_PERSPECTIVES_END] blocks into side-by-side tinted cards."""
    block_re = re.compile(
        r"\[DUAL_PERSPECTIVES_START\]\s*\n(.*?)\n\s*\[DUAL_PERSPECTIVES_END\]",
        flags=re.DOTALL,
    )

    def _extract_field(body: str, key: str, default: str = "") -> str:
        m = re.search(rf"^\[{key}:\s*(.*?)\]\s*$", body, flags=re.MULTILINE)
        return m.group(1).strip() if m else default

    def _build_card(side_cls: str, label: str, subtitle: str, starter: str, line_count: int) -> str:
        safe_label = _apply_inline_md(html_lib.escape(label))
        safe_sub = _apply_inline_md(html_lib.escape(subtitle))
        sub_html = f'<div class="ws-dual-card-sub">{safe_sub}</div>' if safe_sub else ""
        starter_html = (
            f'<div class="ws-dual-starter">{_apply_inline_md(html_lib.escape(starter))}</div>'
            if starter else ""
        )
        n_lines = max(1, min(8, line_count))
        dotted_html = "".join('<div class="ws-dotted-line"></div>' for _ in range(n_lines))
        return (
            f'<div class="ws-dual-card {side_cls}">'
            f'<div class="ws-dual-card-header">{safe_label}</div>'
            f"{sub_html}"
            f"{starter_html}"
            f'<div class="ws-dual-lines">{dotted_html}</div>'
            f"</div>"
        )

    def _rep_block(match):
        body = match.group(1)
        a_label = _extract_field(body, "SIDE_A_LABEL", "SIDE A")
        a_sub = _extract_field(body, "SIDE_A_SUBTITLE")
        a_starter = _extract_field(body, "SIDE_A_STARTER")
        a_lines_raw = _extract_field(body, "SIDE_A_LINES", "4")
        b_label = _extract_field(body, "SIDE_B_LABEL", "SIDE B")
        b_sub = _extract_field(body, "SIDE_B_SUBTITLE")
        b_starter = _extract_field(body, "SIDE_B_STARTER")
        b_lines_raw = _extract_field(body, "SIDE_B_LINES", "4")

        try:
            a_lines = int(a_lines_raw)
        except ValueError:
            a_lines = 4
        try:
            b_lines = int(b_lines_raw)
        except ValueError:
            b_lines = 4

        card_a = _build_card("ws-dual-side-a", a_label, a_sub, a_starter, a_lines)
        card_b = _build_card("ws-dual-side-b", b_label, b_sub, b_starter, b_lines)
        return f'<div class="ws-dual-grid">{card_a}{card_b}</div>'

    return block_re.sub(_rep_block, md)


def _convert_markdown_blocks_and_inlines(page_content: str) -> str:
    """
    Translates markdown blocks, lists, callouts, and inline bold/italics into HTML.
    Applies inline formatting to text content before wrapping in HTML tags.
    """
    lines = page_content.split("\n")
    processed_lines: List[str] = []
    in_callout = False
    callout_lines: List[str] = []

    def flush_callout():
        nonlocal in_callout, callout_lines
        if callout_lines:
            inner_content = "<br>".join(_apply_inline_md(cl) for cl in callout_lines)
            processed_lines.append(
                f'<div class="ws-callout" style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-left: 4px solid #1e3a8a; margin: 0.65rem 0; padding: 0.55rem 0.85rem;">{inner_content}</div>'
            )
            callout_lines = []
        in_callout = False

    for line in lines:
        stripped = line.strip()

        if stripped.startswith(">"):
            in_callout = True
            callout_lines.append(re.sub(r"^>\s*", "", stripped))
            continue
        if in_callout:
            flush_callout()

        if stripped.startswith("####"):
            h_text = _apply_inline_md(stripped.lstrip("#").strip())
            processed_lines.append(f'<div style="font-weight: 700; color: #1e3a8a; font-size: 0.90rem; margin: 0.65rem 0 0.25rem 0;">{h_text}</div>')
            continue
        if stripped.startswith("###"):
            h_text = _apply_inline_md(stripped.lstrip("#").strip())
            processed_lines.append(f'<div style="font-weight: 700; color: #0f172a; font-size: 0.95rem; margin: 0.75rem 0 0.30rem 0;">{h_text}</div>')
            continue

        if re.match(r"^-\s*\[\s*\]\s+", stripped):
            cb_text = _apply_inline_md(re.sub(r"^-\s*\[\s*\]\s+", "", stripped))
            processed_lines.append(
                f'<div class="ws-bullet-prompt" style="margin: 0.30rem 0 0.30rem 0.4rem; line-height: 1.45;"><span class="ws-checkbox"></span>{cb_text}</div>'
            )
            continue

        if re.match(r"^-\s+", stripped):
            b_text = _apply_inline_md(re.sub(r"^-\s+", "", stripped))
            processed_lines.append(f'<div class="ws-bullet-prompt" style="margin: 0.25rem 0 0.25rem 0.5rem; line-height: 1.45;">• {b_text}</div>')
            continue

        num_m = re.match(r"^(\d+)\.\s+(.*)", stripped)
        if num_m:
            item_html = _apply_inline_md(num_m.group(2))
            processed_lines.append(f'<div style="margin: 0.30rem 0; line-height: 1.45;"><b>{num_m.group(1)}.</b> {item_html}</div>')
            continue

        if stripped.startswith("<"):
            processed_lines.append(_apply_inline_md_to_html_text_nodes(line))
        else:
            processed_lines.append(_apply_inline_md(line))

    if in_callout:
        flush_callout()

    joined = "\n".join(processed_lines)
    paragraphs = re.split(r"\n\s*\n", joined)
    out_paras: List[str] = []
    for p in paragraphs:
        p_strip = p.strip()
        if not p_strip:
            continue
        if p_strip.startswith(("<div", "<table", "<ul", "<style")):
            out_paras.append(p_strip)
        else:
            lines_in_p = [ln.strip() for ln in p_strip.split("\n") if ln.strip()]
            if len(lines_in_p) > 1:
                rebuilt = []
                for idx_l, ln_p in enumerate(lines_in_p):
                    is_blk = ln_p.startswith(("<div", "<table", "<ul"))
                    prev_blk = idx_l > 0 and lines_in_p[idx_l - 1].startswith(("<div", "<table", "<ul"))
                    if idx_l > 0 and not is_blk and not prev_blk:
                        rebuilt.append('<br style="margin-bottom: 0.35rem;">')
                    rebuilt.append(ln_p)
                out_paras.append(f'<div style="margin-bottom: 0.50rem; line-height: 1.45;">{"".join(rebuilt)}</div>')
            else:
                out_paras.append(f'<div style="margin-bottom: 0.50rem; line-height: 1.45;">{p_strip}</div>')

    return "\n".join(out_paras)


def _build_student_meta_row(is_es: bool, compact_margin: bool = False) -> str:
    """Returns standardized student header row (Name/Date/Period or Nombre/Fecha/Período)."""
    mb = "0.45rem" if compact_margin else "0.65rem"
    pb = "0.22rem" if compact_margin else "0.30rem"
    fs = "0.78rem" if compact_margin else "0.80rem"
    if is_es:
        fields = "<span><b>Nombre:</b> ___________________________</span><span><b>Fecha:</b> _____________</span><span><b>Período:</b> ________</span>"
    else:
        fields = "<span><b>Name:</b> ___________________________</span><span><b>Date:</b> _____________</span><span><b>Period:</b> ________</span>"
    return (
        f'<div class="ws-name-date-row" style="display: flex; justify-content: space-between; font-size: {fs}; color: #64748b; margin-bottom: {mb}; border-bottom: 1px solid #e2e8f0; padding-bottom: {pb};">\n'
        f"{fields}\n"
        f"</div>\n"
    )


def format_booklet_for_web(booklet_md: str) -> str:
    """Transforms compiled booklet and standalone strategy markdown into styled HTML."""
    if not booklet_md:
        return ""

    # Filter out empty pages BEFORE computing page parity so leading/double [PAGE_BREAK]s never flip headers
    raw_pages = booklet_md.split("[PAGE_BREAK]")
    pages = [sanitize_export_text(p) for p in raw_pages]
    pages = [p for p in pages if p.strip()]
    if not pages:
        return ""

    formatted_pages: List[str] = []
    has_cover_page = bool(
        re.search(r"^#\s+(?:Chapter|Capítulo)\s+\d+:", pages[0], flags=re.MULTILINE)
    )

    for page_idx, page in enumerate(pages):
        explicit_side = None
        packed_count = 0
        meta_m = re.search(
            r"^\s*\[PACKED_PAGE_META:\s*side=(left|right)\s*\|\s*count=(\d+)\]\s*\n*",
            page,
            flags=re.MULTILINE | re.IGNORECASE,
        )
        if meta_m:
            explicit_side = meta_m.group(1).lower()
            packed_count = int(meta_m.group(2))
            page = page[:meta_m.start()] + page[meta_m.end():]

        page = _convert_md_table_to_html(page)
        page = _convert_dual_perspectives_to_html(page)
        page = re.sub(r"(?m)^\s*\.{10,}\s*$", '<div class="ws-dotted-line"></div>', page)
        page = re.sub(r"(?m)^\s*_{8,}\s*$", '<div class="ws-solid-line"></div>', page)

        def _rep_eol_writing_line(m):
            prefix = m.group(1).strip()
            line_tok = m.group(2)
            is_dotted = line_tok.startswith(".")
            is_bullet = bool(re.match(r"^-\s+", prefix))
            clean_prefix = re.sub(r"^-\s+", "", prefix) if is_bullet else prefix
            vis_len = _visible_text_len(clean_prefix)

            if vis_len <= 26 and not re.match(r"^(?:Gist for|Idea clave para)\b", re.sub(r"[*_]+", "", clean_prefix).strip()):
                fill_cls = "ws-fill-dotted" if is_dotted else "ws-fill-solid"
                label_html = _apply_inline_md(clean_prefix)
                if is_bullet:
                    return (
                        f'<div class="ws-prompt-fill-row ws-bullet-prompt" style="margin: 0.25rem 0 0.25rem 0.5rem;">'
                        f'<span class="ws-prompt-fill-label">• {label_html}</span>'
                        f'<span class="{fill_cls}"></span></div>'
                    )
                return (
                    f'<div class="ws-prompt-fill-row">'
                    f'<span class="ws-prompt-fill-label">{label_html}</span>'
                    f'<span class="{fill_cls}"></span></div>'
                )

            line_cls = "ws-dotted-line" if is_dotted else "ws-solid-line"
            return f'{prefix}\n<div class="{line_cls}"></div>'

        page = re.sub(
            r"(?m)^(?![<|])(.*\S)\s+(_{30,}|\.{25,})\.?\s*$",
            _rep_eol_writing_line,
            page,
        )
        page = _replace_inline_blanks(page)

        page = re.sub(
            r"\[CENTER_HEADING:\s*([^\]]+)\]",
            r'<div style="text-align: center; font-size: 1.05rem; font-weight: 700; color: #1e3a8a; margin: 1.15rem 0 0.5rem 0; letter-spacing: 0.02em;">\1</div>',
            page,
        )

        def _replace_grade_box(match):
            box_text = match.group(1).strip()
            return (
                f'<div class="ws-grade-box-wrapper" style="display: flex; justify-content: flex-end; margin: 1.15rem 0 0.35rem 0;">'
                f'<div class="ws-grade-box" style="font-size: 0.88rem; font-weight: 700; color: #1e3a8a; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 4px; padding: 0.35rem 0.85rem; letter-spacing: 0.03em;">'
                f"{box_text}"
                f"</div></div>"
            )

        page = re.sub(r"\[GRADE_BOX:\s*([^\]]+)\]", _replace_grade_box, page)

        # Exemplar page
        if re.search(r"^#\s+(?:Student Exemplar & Answer Key|Modelo y clave de respuestas para el docente):", page, flags=re.MULTILINE):
            is_es_ex = bool(re.search(r"Modelo y clave de respuestas", page, flags=re.IGNORECASE))

            def _rep_ex_header(m):
                sec_id = m.group(1).strip()
                strat = m.group(2).strip()
                badge_title = f"Modelo auténtico de estudiante de 8.º grado • Sec. {sec_id}" if is_es_ex else f"Authentic 8th-Grade Student Exemplar • Sec. {sec_id}"
                score_label = "Puntuación: 100/100" if is_es_ex else "Score: 100/100"
                return (
                    f'<div class="ws-title-badge ws-badge-green">{badge_title}</div>\n'
                    f'<div style="font-size: 1.15rem; font-weight: 700; color: #064e3b; margin: 0.15rem 0 0.25rem 0;">{strat} — <span style="color: #10b981;">{score_label}</span></div>\n'
                )

            page = re.sub(
                r"^#\s+(?:Student Exemplar & Answer Key|Modelo y clave de respuestas para el docente):\s*(?:Sec\.|Secs\.|Secciones|Sección)?\s*([^—]+?)\s*—\s*([^\n]+)",
                _rep_ex_header,
                page,
                flags=re.MULTILINE,
            )

            def _rep_ref_line(m):
                lbl = m.group(1).strip()
                val = m.group(2).strip()
                return f'<div style="font-size: 0.82rem; color: #047857; margin-bottom: 0.75rem; border-bottom: 1px solid #bbf7d0; padding-bottom: 0.4rem;"><b>{lbl}:</b> {val}</div>'

            page = re.sub(
                r"^\*\*(Textbook Reference|Referencia del libro):\*\*\s*(.*?)(?=\n)",
                _rep_ref_line,
                page,
                flags=re.MULTILINE,
            )
            page = re.sub(r"^###\s+(?:Authentic 8th-Grade Student Model Response|Respuesta modelo auténtica de estudiante de 8.º grado)\n+", "", page, flags=re.MULTILINE)
            page = re.sub(r"^>\s*\*(?:Student Response Sample for|Muestra de respuesta del estudiante para) [^\*]+\*:\n+", "", page, flags=re.MULTILINE)

            def _rep_ex_bullet(m):
                label = m.group(1).strip()
                ans = m.group(2).strip()
                return (
                    f'<div style="margin-bottom: 0.75rem;">\n'
                    f'<div style="font-weight: 700; color: #064e3b; font-size: 0.86rem; margin-bottom: 0.2rem;">{label}:</div>\n'
                    f'<div class="ws-student-answer" style="display: block; padding: 0.45rem 0.65rem; font-size: 0.88rem; line-height: 1.45;">{ans}</div>\n'
                    f"</div>"
                )

            page = re.sub(r"^\s*-\s+\*\*([^\:]+)\:\s*(.*?)\*\*", _rep_ex_bullet, page, flags=re.MULTILINE)

            def _rep_grounding(m):
                lbl = m.group(1).strip()
                pg = m.group(2).strip()
                raw_txt = m.group(3).strip()
                clean_txt = re.sub(r'^[\s*"\']+|[\s*"\']+$', "", raw_txt)
                return (
                    f'<div class="ws-callout" style="background: #ffffff; border: 1.5px solid #a7f3d0; border-left: 5px solid #10b981; margin-top: 0.85rem; font-size: 0.83rem; color: #14532d;">\n'
                    f'<b>{lbl} (p. {pg}):</b> "<i>{clean_txt}</i>"\n'
                    f"</div>"
                )

            page = re.sub(
                r"^\*(Textbook Source Grounding|Fundamentación en el libro de texto) \((?:p\.|pág\.)\s*([A-Za-z]?\d+)\):\*\s*(.*)",
                _rep_grounding,
                page,
                flags=re.MULTILINE,
            )

            formatted_pages.append(f'<div class="ws-exemplar-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>')

        # Cover page
        elif re.search(r"^#\s+(?:Chapter|Capítulo)\s+\d+:", page, flags=re.MULTILINE):
            is_es_cov = bool(re.search(r"^#\s+Capítulo\s+\d+:", page, flags=re.MULTILINE))

            def _rep_cov_header(m):
                prefix = m.group(1).strip()
                cnum = m.group(2).strip()
                ctitle = m.group(3).strip()
                edition = m.group(4).strip()
                is_scaf = ("scaffolded" in edition.lower()) or ("apoyo" in edition.lower())
                badge_cls = "ws-badge-amber" if is_scaf else "ws-badge-blue"
                name_row = _build_student_meta_row(is_es_cov, compact_margin=True)
                return (
                    f'<div class="ws-title-badge {badge_cls}">{prefix} {cnum} • {edition}</div>\n'
                    f'<div style="font-size: 1.18rem; font-weight: 800; color: #0f172a; margin: 0.15rem 0 0.25rem 0;">{prefix} {cnum}: {ctitle}</div>\n'
                    f"{name_row}"
                )

            page = re.sub(
                r"^#\s+(Chapter|Capítulo)\s+(\d+):\s*([^\n—]+)\s*—\s*([^\n]+)",
                _rep_cov_header,
                page,
                flags=re.MULTILINE,
            )
            row_count = len(re.findall(r"<tr\b", page))
            cov_cls = "ws-container ws-cover-compact" if row_count >= 10 else "ws-container"
            formatted_pages.append(
                f'<div class="{cov_cls}" style="border: 2px solid #3b82f6; background: #ffffff;">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>'
            )

        # Standard or Packed Student Section Handout
        elif re.search(r"^##\s+(?:Section|Sección|Sections|Secciones)\s+[\d\.\–\-,]+", page, flags=re.MULTILINE):
            is_es_page = bool(re.search(r"^##\s+(?:Sección|Secciones)", page, flags=re.MULTILINE))

            def _rep_handout_header(m):
                sec_lbl = m.group(1).strip()
                sec_id = m.group(2).strip()
                full_rest = m.group(3).strip()
                is_scaf = ("scaffolded" in full_rest.lower()) or ("apoyo" in full_rest.lower())

                pg_match = re.search(r"\((?:(?:Textbook|Libro de texto)\s+)?(?:pp?|págs?)\.\s*([^\)]+)\)", full_rest, flags=re.IGNORECASE)
                pgs_str = (f"(págs. {pg_match.group(1)})" if is_es_page else f"(pp. {pg_match.group(1)})") if pg_match else ""

                clean_title = re.sub(r"\((?:(?:Textbook|Libro de texto)\s+)?(?:pp?|págs?)\.[^\)]+\)", "", full_rest, flags=re.IGNORECASE)
                clean_title = re.sub(r"\*?\([^\)]*(?:scaffolded|apoyo didáctico)[^\)]*\)\*?", "", clean_title, flags=re.IGNORECASE)
                clean_title = re.sub(r"\s*—\s*(?:Part|Parte)\s*2\s*$", "", clean_title, flags=re.IGNORECASE).strip()

                badge_cls = "ws-badge-amber" if is_scaf else "ws-badge-blue"
                pgs_formatted = f' <span style="font-size: 0.72rem; font-weight: 600; opacity: 0.9;">{pgs_str}</span>' if pgs_str else ""

                if explicit_side in ("left", "right"):
                    is_right_page = (explicit_side == "right")
                else:
                    content_idx = (page_idx - 1) if (has_cover_page and page_idx > 0) else page_idx
                    is_right_page = (content_idx % 2 == 1) or ("part 2" in full_rest.lower()) or ("parte 2" in full_rest.lower())

                if is_es_page:
                    sec_name_clean = "Secciones" if "secc" in sec_lbl.lower() and "es" in sec_lbl.lower() else "Sección"
                    badge_markup = f'<div class="ws-title-badge-wrapper" style="margin-bottom: 0.35rem;"><span class="ws-title-badge {badge_cls}">Ficha de trabajo {sec_name_clean} {sec_id} • {clean_title}{pgs_formatted}</span></div>\n'
                else:
                    sec_name_clean = "Sections" if sec_lbl.lower().startswith("section") and sec_lbl.lower().endswith("s") else "Section"
                    badge_markup = f'<div class="ws-title-badge-wrapper" style="margin-bottom: 0.35rem;"><span class="ws-title-badge {badge_cls}">{sec_name_clean} {sec_id} Handout • {clean_title}{pgs_formatted}</span></div>\n'

                meta_row = "" if is_right_page else _build_student_meta_row(is_es_page)
                return badge_markup + meta_row

            page = re.sub(
                r"^##\s+(Section|Sección|Sections|Secciones)\s+([\d\.\–\-]+(?:,\s*[\d\.]+)*):?\s+(.*)",
                _rep_handout_header,
                page,
                flags=re.MULTILINE,
            )

            def _rep_strategy_focus(m):
                lbl = m.group(1).strip()
                focus_content = m.group(2).strip()
                clean_focus = re.sub(r"\s*\([A-Z]{3,4}\s+[^)]+\)", "", focus_content).strip()
                clean_focus = re.sub(r"(?i)optional\s+twr:\s*", "", clean_focus).strip()
                clean_focus = re.sub(r"(?i)^twr:\s*", "", clean_focus).strip()
                return (
                    f'<div class="ws-strategy-focus" style="background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4px solid #3b82f6; border-radius: 6px; padding: 0.45rem 0.75rem; margin-bottom: 0.75rem; font-size: 0.85rem; color: #1e3a8a;">'
                    f"<b>{lbl}:</b> {clean_focus}"
                    f"</div>"
                )

            page = re.sub(
                r"^>\s*\*\*(Strategy Focus|Enfoque de la estrategia):\*\*\s*(.*?)(?=\n)",
                _rep_strategy_focus,
                page,
                flags=re.MULTILINE,
            )

            def _rep_pmi_callout(m):
                lbl = m.group(1).strip()
                pg = m.group(2).strip()
                raw_txt = m.group(3).strip()
                clean_txt = re.sub(r'^[\s*"\']+|[\s*"\']+$', "", raw_txt)
                heading = f"{lbl} (pág. {pg})" if is_es_page else f"{lbl} (p. {pg})"
                return (
                    f'<div class="ws-callout ws-pmi-callout" style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-left: 4px solid #1e3a8a; margin: 0.75rem 0;">\n'
                    f'<div style="font-size: 0.75rem; font-weight: 700; color: #1e3a8a; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.2rem;">{heading}</div>\n'
                    f'<div style="font-style: italic; color: #1e293b; font-size: 0.90rem;">"{clean_txt}"</div>\n'
                    f"</div>"
                )

            page = re.sub(
                r"^>\s*\*\*(Textbook (?:Printed|Basic) Main Idea|Idea principal(?: básica)? del libro(?: de texto)?)\s*\((?:p\.|pág\.)\s*([A-Za-z]?\d+)\):\*\*\s*(.*)",
                _rep_pmi_callout,
                page,
                flags=re.MULTILINE,
            )

            def _rep_gist_label(m):
                sh_name = m.group(1).strip()
                sub_label = "Idea clave de 10 palabras:" if is_es_page else "10-Word Subheading Gist:"
                return f'<div style="font-weight: 600; color: #1e3a8a; font-size: 0.88rem; margin: 0.65rem 0 0.15rem 0;">• {sh_name}:</div><div style="font-style: italic; color: #64748b; font-size: 0.80rem;">{sub_label}</div>'

            page = re.sub(
                r"^\s*-\s+\*\*(?:Gist for|Idea clave para)\s+([^\n:]+):\*\*",
                _rep_gist_label,
                page,
                flags=re.MULTILINE,
            )

            page = re.sub(
                r"^###\s+([^\n]+)",
                r'<div style="font-weight: 700; color: #0f172a; font-size: 0.95rem; margin: 0.85rem 0 0.35rem 0;">\1</div>',
                page,
                flags=re.MULTILINE,
            )

            if "[PACKED_BLOCK_START:" in page:
                block_pattern = re.compile(
                    r"\[PACKED_BLOCK_START:\s*([^\]]+)\]\s*\n(.*?)\n\s*\[PACKED_BLOCK_END\]",
                    flags=re.DOTALL,
                )
                first_m = block_pattern.search(page)
                last_end = 0
                card_htmls: List[str] = []
                for bm in block_pattern.finditer(page):
                    meta_parts = [p.strip() for p in bm.group(1).split("|")]
                    b_code = meta_parts[0] if len(meta_parts) > 0 else ""
                    b_title = meta_parts[1] if len(meta_parts) > 1 else ""
                    b_pages = meta_parts[2] if len(meta_parts) > 2 else ""
                    b_strat = meta_parts[3] if len(meta_parts) > 3 else ""
                    b_ed = meta_parts[4].lower() if len(meta_parts) > 4 else "standard"
                    b_body_html = _convert_markdown_blocks_and_inlines(bm.group(2).strip())

                    pg_tag = f"(págs. {b_pages})" if (is_es_page and b_pages) else (f"(pp. {b_pages})" if b_pages else "")
                    scaf_cls = " ws-packed-block-scaf" if b_ed == "scaffolded" else ""
                    card_htmls.append(
                        f'<div class="ws-packed-block{scaf_cls}">'
                        f'<div class="ws-packed-block-header">'
                        f'<div><span class="ws-packed-block-title">Sec. {b_code}: {b_title}</span>'
                        f'<span class="ws-packed-block-pages">{pg_tag}</span></div>'
                        f'<div class="ws-packed-block-strat">{b_strat}</div>'
                        f"</div>"
                        f'<div class="ws-packed-block-body">{b_body_html}</div>'
                        f"</div>"
                    )
                    last_end = bm.end()

                prefix_html = _convert_markdown_blocks_and_inlines(page[:first_m.start()].strip()) if first_m else ""
                suffix_html = _convert_markdown_blocks_and_inlines(page[last_end:].strip()) if last_end else ""
                stack_html = '<div class="ws-packed-blocks-stack">\n' + "\n".join(card_htmls) + "\n</div>"

                actual_cnt = max(packed_count, len(card_htmls))
                density_cls = "ws-packed-3up" if actual_cnt >= 3 else "ws-packed-2up"
                wrapped_page = (
                    f'<div class="ws-container ws-packed-page {density_cls}">\n'
                    f"{prefix_html}\n{stack_html}\n{suffix_html}\n"
                    f"</div>"
                )
            else:
                wrapped_page = f'<div class="ws-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>'
            formatted_pages.append(wrapped_page)

        else:
            formatted_pages.append(f'<div class="ws-container">\n{_convert_markdown_blocks_and_inlines(page.strip())}\n</div>')

    page_break_divider = (
        '\n\n<div class="ws-page-break" data-page-break="true" style="margin: 2.5rem 0 2rem 0; border-top: 2px dashed #cbd5e1; text-align: center;">'
        '<span style="background: #ffffff; color: #64748b; font-size: 0.78rem; font-weight: 700; padding: 0.25rem 0.85rem; border: 1.5px solid #cbd5e1; border-radius: 9999px; position: relative; top: -12px; text-transform: uppercase; letter-spacing: 0.06em;">'
        "Page Break"
        "</span></div>\n\n"
    )

    full_html = page_break_divider.join(formatted_pages)
    return f"{COMMON_CSS}\n{full_html}"
