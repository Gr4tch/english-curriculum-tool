"""
Major-section 2-page spread auto-packing, compact block rendering, and cover page generation.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Tuple

from src.curriculum.loader import (
    build_dynamic_section_knowledge,
    load_ch5_knowledge_base,
    read_markdown_cached,
)
from src.curriculum.models import FooterMode
from src.curriculum.registry import get_strategy_spec
from src.curriculum.strategies.cloze import (
    build_whole_section_cloze_content,
    get_section_comprehension_questions,
)
from src.i18n import get_localized_essential_question, get_localized_section_meta
from src.rendering.guardrails import SOLID_LINE, sanitize_export_text
from src.strategy_bank import CHAPTER_STANDARDS_MAP

PACKED_PAGE_BUDGET_UNITS = 30.0
LEFT_PAGE_HEADER_OVERHEAD_UNITS = 2.2
MAX_BLOCKS_PER_PAGE = 4

DEFAULT_SPREAD_STRATEGY_ROTATION: List[Tuple[str, str]] = [
    ("reading_organizer", "read_01_cause_effect"),
    ("central_idea", "ci_01_subheading_gist"),
    ("central_idea", "ci_03_what_so_what"),
    ("reading_organizer", "read_04_sequence_timeline"),
    ("twr", "twr_because_but_so"),
    ("reading_organizer", "read_02_say_something"),
]


def get_major_section_key(section_meta: Dict[str, Any]) -> str:
    """Extracts the major section group prefix (e.g., '1.1' -> '1', 'DOI' -> 'DOI')."""
    code = str(section_meta.get("section_code", "")).strip()
    if "." in code:
        return code.split(".", 1)[0].strip()
    return code or "1"


def group_sections_by_major(sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Groups a chapter's ordered subsections by their major section prefix."""
    groups: List[Dict[str, Any]] = []
    by_key: Dict[str, Dict[str, Any]] = {}
    for sec in sections or []:
        mkey = get_major_section_key(sec)
        if mkey not in by_key:
            entry = {"major_key": mkey, "sections": []}
            by_key[mkey] = entry
            groups.append(entry)
        by_key[mkey]["sections"].append(sec)

    for g in groups:
        secs = g["sections"]
        first_c = str(secs[0].get("section_code", g["major_key"]))
        last_c = str(secs[-1].get("section_code", g["major_key"]))
        codes_range = first_c if first_c == last_c else f"{first_c}–{last_c}"
        g["codes_range"] = codes_range
        if g["major_key"].isdigit():
            g["label"] = f"Section {g['major_key']} ({codes_range})"
        else:
            g["label"] = f"{secs[0].get('title', g['major_key'])} ({codes_range})"
    return groups


def get_page_blocks(page_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Normalizes any tray page dict (multi-block packed or legacy flat) into block dicts."""
    if not isinstance(page_cfg, dict):
        return []
    blocks = page_cfg.get("blocks")
    if isinstance(blocks, list) and blocks:
        return blocks
    if page_cfg.get("section_meta"):
        return [
            {
                "section_meta": page_cfg["section_meta"],
                "strategy_type": page_cfg.get("strategy_type", "central_idea"),
                "strategy_code": page_cfg.get("strategy_code", "ci_01_subheading_gist"),
                "is_scaffolded": bool(page_cfg.get("is_scaffolded", False)),
                "raw_passage_md": page_cfg.get("raw_passage_md", ""),
                "selected_paragraphs": page_cfg.get("selected_paragraphs"),
                "cloze_density": page_cfg.get("cloze_density", "standard"),
            }
        ]
    return []


def estimate_subsection_block_units(
    block_cfg: Dict[str, Any],
    blocks_on_page: int = 2,
) -> float:
    """Estimates vertical layout height in layout units (1 Letter page ~ 30 units)."""
    s_meta = block_cfg.get("section_meta") or {}
    s_code = str(block_cfg.get("strategy_code", "ci_01_subheading_gist"))
    raw_md = block_cfg.get("raw_passage_md", "") or ""
    if not raw_md and s_meta.get("md_file"):
        raw_md = read_markdown_cached(s_meta["md_file"])

    sub_count = 2
    sec_code_str = str(s_meta.get("section_code", ""))
    ch5_kb = load_ch5_knowledge_base()
    if s_meta.get("chapter_num") == 5 and sec_code_str in ch5_kb:
        sub_count = max(1, min(2, len(ch5_kb[sec_code_str].get("subheadings", []))))
    elif raw_md:
        found_sh = re.findall(r"^####\s+\d+\.", raw_md, flags=re.MULTILINE)
        if found_sh:
            sub_count = max(1, min(2, len(found_sh)))

    vocab_count = min(4, len(s_meta.get("official_vocab") or []))
    spec = get_strategy_spec(s_code)

    if s_code == "read_06_whole_section_cloze":
        base = 14.5 if blocks_on_page <= 2 else 10.2
    elif s_code in ("crit_04_dok_questions", "crit_02_read_and_infer_menu"):
        base = 15.0 if sub_count >= 2 else 12.5
    elif s_code in ("crit_01_read_and_infer_focus", "ci_04_cer_paragraph", "pmi_02_subheading_focus"):
        base = 13.5 if sub_count >= 2 else 11.0
    elif s_code in ("read_01_cause_effect", "read_04_sequence_timeline", "read_05_compare_perspectives", "crit_03_problem_solution"):
        base = 12.8 if sub_count >= 2 else 9.8
    elif s_code in ("ci_01_subheading_gist", "ci_02_box_and_bullets", "read_02_say_something", "twr_because_but_so", "twr_kernel_expansion", "twr_spo"):
        base = 12.4 if sub_count >= 2 else 9.6
    elif s_code == "vocab_deep_dive":
        base = 8.5 + (max(1, vocab_count) * 1.1)
    elif spec is not None:
        base = spec.height_units[1] if sub_count >= 2 else spec.height_units[0]
    else:
        base = 12.0 if sub_count >= 2 else 9.5

    if blocks_on_page >= 3:
        base *= 0.78

    return round(base, 1)


def estimate_page_fill_pct(page_cfg: Dict[str, Any]) -> Tuple[float, float, int]:
    """Returns (used_units, budget_units, fill_pct) for a tray page."""
    blocks = get_page_blocks(page_cfg)
    n_blocks = len(blocks)
    if n_blocks == 0:
        return 0.0, PACKED_PAGE_BUDGET_UNITS, 0

    side = page_cfg.get("spread_side", "left")
    header_overhead = LEFT_PAGE_HEADER_OVERHEAD_UNITS if side == "left" else 1.0
    if n_blocks == 1:
        used = header_overhead + estimate_subsection_block_units(blocks[0], blocks_on_page=1)
    else:
        used = header_overhead + sum(estimate_subsection_block_units(b, blocks_on_page=n_blocks) for b in blocks)
    pct = int(round((used / PACKED_PAGE_BUDGET_UNITS) * 100))
    return round(used, 1), PACKED_PAGE_BUDGET_UNITS, pct


def auto_pack_major_section_spread(
    blocks: List[Dict[str, Any]],
    spread_id: str = "",
    major_key: str = "",
) -> List[Dict[str, Any]]:
    """Partitions ordered subsection blocks across a 2-page spread (Left + Right)."""
    if not blocks:
        return []

    n = len(blocks)
    if not major_key:
        major_key = get_major_section_key(blocks[0].get("section_meta", {}))
    if not spread_id:
        ch_num = blocks[0].get("section_meta", {}).get("chapter_num", 1)
        spread_id = f"ch{ch_num}_sec{major_key}"

    if n == 1:
        return [
            {
                "page_mode": "packed",
                "spread_id": spread_id,
                "spread_side": "left",
                "major_section": major_key,
                "blocks": [blocks[0]],
            }
        ]

    best_k = max(1, n // 2)
    best_score = (9999.0, 9999.0)
    for k in range(1, n):
        left_b = blocks[:k]
        right_b = blocks[k:]
        left_load = LEFT_PAGE_HEADER_OVERHEAD_UNITS + sum(
            estimate_subsection_block_units(b, blocks_on_page=2) for b in left_b
        )
        right_load = 1.0 + sum(
            estimate_subsection_block_units(b, blocks_on_page=2) for b in right_b
        )
        peak = max(left_load, right_load)
        diff = abs(left_load - right_load)
        tie_break = diff + (0.35 if len(left_b) > len(right_b) else 0.0)
        cand_score = (round(peak, 2), round(tie_break, 2))
        if cand_score < best_score:
            best_score = cand_score
            best_k = k

    return [
        {
            "page_mode": "packed",
            "spread_id": spread_id,
            "spread_side": "left",
            "major_section": major_key,
            "blocks": blocks[:best_k],
        },
        {
            "page_mode": "packed",
            "spread_id": spread_id,
            "spread_side": "right",
            "major_section": major_key,
            "blocks": blocks[best_k:],
        },
    ]


def build_major_section_spread_pages(
    sections_in_major: List[Dict[str, Any]],
    chapter_num: int,
    major_key: str,
    resolve_md_fn: Any = None,
    is_scaffolded: bool = False,
) -> List[Dict[str, Any]]:
    """Builds a ready-to-edit 2-page spread for a major section with varied default strategies."""
    blocks: List[Dict[str, Any]] = []
    for idx, sec in enumerate(sections_in_major):
        raw_md = ""
        md_file = sec.get("md_file")
        if md_file:
            if resolve_md_fn is not None:
                p = resolve_md_fn(md_file)
                raw_md = read_markdown_cached(str(p)) if p else ""
            else:
                raw_md = read_markdown_cached(md_file)

        s_type, s_code = DEFAULT_SPREAD_STRATEGY_ROTATION[idx % len(DEFAULT_SPREAD_STRATEGY_ROTATION)]
        blocks.append({
            "section_meta": sec,
            "strategy_type": s_type,
            "strategy_code": s_code,
            "is_scaffolded": is_scaffolded,
            "raw_passage_md": raw_md,
            "cloze_density": "standard",
            "selected_paragraphs": None,
        })

    return auto_pack_major_section_spread(
        blocks=blocks,
        spread_id=f"ch{chapter_num}_sec{major_key}",
        major_key=major_key,
    )


def merge_tray_pages(
    tray_pages: List[Dict[str, Any]],
    source_idx: int,
    target_idx: int,
    max_blocks: int = MAX_BLOCKS_PER_PAGE,
) -> Tuple[List[Dict[str, Any]], int]:
    """Merges source_idx page blocks onto target_idx page and removes source_idx."""
    n = len(tray_pages)
    if not (0 <= source_idx < n) or not (0 <= target_idx < n) or source_idx == target_idx:
        raise ValueError("Invalid page indices for merge.")

    pages = copy.deepcopy(tray_pages)
    target_page = pages[target_idx]
    source_page = pages[source_idx]
    target_blocks = get_page_blocks(target_page)
    source_blocks = get_page_blocks(source_page)
    if not target_blocks or not source_blocks:
        raise ValueError("Cannot merge empty pages.")

    combined_blocks = list(target_blocks) + list(source_blocks)
    if len(combined_blocks) > max_blocks:
        raise ValueError(f"Cannot merge: a single page can hold at most {max_blocks} sections.")

    merged_page = {
        "page_mode": "packed",
        "spread_id": target_page.get("spread_id", ""),
        "spread_side": target_page.get("spread_side", "left"),
        "major_section": target_page.get("major_section")
        or get_major_section_key(combined_blocks[0].get("section_meta", {})),
        "blocks": combined_blocks,
    }
    pages[target_idx] = merged_page
    pages.pop(source_idx)
    new_target_idx = target_idx - 1 if source_idx < target_idx else target_idx
    return pages, new_target_idx


def reorder_tray_pages(
    tray_pages: List[Dict[str, Any]],
    source_idx: int,
    insert_idx: int,
) -> Tuple[List[Dict[str, Any]], int, bool]:
    """Moves tray_pages[source_idx] to the gap index insert_idx (0..len). Returns (pages, new_idx, changed)."""
    n = len(tray_pages)
    if not (0 <= source_idx < n) or not (0 <= insert_idx <= n):
        raise ValueError("Invalid page indices for reorder.")

    pages = list(tray_pages)
    dest_idx = insert_idx - 1 if insert_idx > source_idx else insert_idx
    dest_idx = max(0, min(dest_idx, n - 1))
    if dest_idx == source_idx:
        return pages, source_idx, False

    moved = pages.pop(source_idx)
    pages.insert(dest_idx, moved)
    return pages, dest_idx, True


def split_block_to_standalone_page(
    tray_pages: List[Dict[str, Any]],
    page_idx: int,
    block_idx: int,
) -> Tuple[List[Dict[str, Any]], int]:
    """Extracts block_idx from page_idx into a new standalone page inserted immediately after page_idx."""
    n = len(tray_pages)
    if not (0 <= page_idx < n):
        raise ValueError("Invalid page index for split.")

    pages = copy.deepcopy(tray_pages)
    blocks = get_page_blocks(pages[page_idx])
    if len(blocks) <= 1 or not (0 <= block_idx < len(blocks)):
        raise ValueError("Cannot split: page must have at least 2 blocks and a valid block index.")

    popped = blocks.pop(block_idx)
    pages[page_idx]["blocks"] = blocks
    if len(blocks) == 1 and not pages[page_idx].get("spread_id"):
        pages[page_idx]["page_mode"] = "standalone"

    new_page = {
        "page_mode": "standalone",
        "spread_id": "",
        "spread_side": "left",
        "major_section": get_major_section_key(popped.get("section_meta", {})),
        "blocks": [popped],
    }
    new_page_idx = page_idx + 1
    pages.insert(new_page_idx, new_page)
    return pages, new_page_idx


def _compact_markdown_for_packed_slot(md_body: str, blocks_on_page: int) -> str:
    """Compacts a subsection strategy markdown body so 2 or 3 subsections fit cleanly on 1 Letter page."""
    cleaned = re.sub(r"(?m)^\[GRADE_BOX:[^\]]+\]\s*$", "", md_body)
    cleaned = re.sub(r"(?m)^##\s+(?:Section|Sección|Sections|Secciones)\s+[^\n]+\n*", "", cleaned)
    cleaned = re.sub(r"(?m)^>\s*\*\*(?:Strategy Focus|Enfoque de la estrategia):\*\*[^\n]*\n*", "", cleaned)

    lines = cleaned.splitlines()
    out_lines: List[str] = []
    consecutive_blank_lines = 0
    max_consec_writing = 1 if blocks_on_page >= 3 else 2

    for ln in lines:
        s = ln.strip()
        if s.startswith("|") and s.endswith("|"):
            if blocks_on_page >= 3:
                ln = re.sub(r"(<br>\s*_{20,})\s*<br>\s*_{20,}", r"\1", ln)
                ln = re.sub(r"(_{20,})\s*<br>\s*_{20,}", r"\1", ln)
            elif blocks_on_page == 2:
                ln = re.sub(r"((?:<br>)?\s*_{20,}\s*<br>\s*_{20,})\s*<br>\s*_{20,}", r"\1", ln)
            consecutive_blank_lines = 0
            out_lines.append(ln)
            continue

        if re.match(r"^\[(SIDE_A_LINES|SIDE_B_LINES):\s*\d+\]$", s):
            target_lines = 2 if blocks_on_page >= 3 else 3
            tag = "SIDE_A_LINES" if s.startswith("[SIDE_A_LINES:") else "SIDE_B_LINES"
            consecutive_blank_lines = 0
            out_lines.append(f"[{tag}: {target_lines}]")
            continue

        if re.match(r"^[\._]{15,}$", s):
            consecutive_blank_lines += 1
            if consecutive_blank_lines <= max_consec_writing:
                out_lines.append(ln)
            continue
        consecutive_blank_lines = 0
        out_lines.append(ln)

    return re.sub(r"\n{3,}", "\n\n", "\n".join(out_lines)).strip()


def format_packet_footer_token(
    footer_mode: str,
    label: str,
    lang: str = "en",
) -> str:
    """Formats the page-level footer grade box according to the teacher's selected FooterMode."""
    mode = FooterMode.normalize(footer_mode)
    if mode == FooterMode.NONE.value:
        return ""
    if mode == FooterMode.POINTS_10.value:
        return f"[GRADE_BOX: {label}   _____/10]"
    if mode == FooterMode.STAMP_BOX.value:
        lbl = "Sello / Firma" if lang == "es" else "Stamp / Initials"
        return f"[GRADE_BOX: {label}   {lbl}: _________]"
    if mode == FooterMode.GB_BLANK_SCORE.value:
        lbl = "Calificación" if lang == "es" else "Score"
        return f"[GRADE_BOX: {label}   {lbl}: _________]"
    return f"[GRADE_BOX: {label}   _____/100]"


def build_compact_subsection_block(
    block_cfg: Dict[str, Any],
    blocks_on_page: int = 2,
    lang: str = "en",
) -> Dict[str, Any]:
    """Generates a compact, passage-grounded student block + teacher answer key block."""
    from src.curriculum.assembler import build_standalone_strategy_handout

    is_es = (lang == "es")
    s_meta = block_cfg["section_meta"]
    if is_es:
        s_meta = get_localized_section_meta(s_meta, lang="es")

    s_type = block_cfg.get("strategy_type", "central_idea")
    s_code = block_cfg.get("strategy_code", "ci_01_subheading_gist")
    is_scaf = bool(block_cfg.get("is_scaffolded", False))
    raw_md = block_cfg.get("raw_passage_md", "") or ""
    if (not raw_md or is_es) and s_meta.get("md_file"):
        raw_md = read_markdown_cached(s_meta["md_file"])

    sec_code = str(s_meta.get("section_code", "?"))
    sec_title = s_meta.get("title", "Section")
    pp = s_meta.get("printed_pages", "")

    if s_code == "read_06_whole_section_cloze":
        kb = build_dynamic_section_knowledge(s_meta, raw_md, lang=lang)
        max_words = 155 if blocks_on_page <= 2 else 105
        cloze_data = build_whole_section_cloze_content(
            s_meta,
            kb,
            markdown_text=raw_md,
            lang=lang,
            selected_paragraphs=block_cfg.get("selected_paragraphs"),
            cloze_density="standard",
            compact_half_page=True,
            compact_max_words=max_words,
        )
        strat_label = "Lectura CLOZE compacta" if is_es else "Compact CLOZE Reading"
        wb_str = ", ".join(cloze_data.get("word_bank", []))
        wb_count = len(cloze_data.get("word_bank", []))
        comp_qs = cloze_data.get("comp_qs") or get_section_comprehension_questions(
            s_meta, kb, lang=lang, selected_paragraphs=block_cfg.get("selected_paragraphs")
        )
        q1 = comp_qs["q1"]

        body_parts: List[str] = []
        if is_es:
            dir_line = (
                f"**Instrucciones:** Usa el banco de palabras y las págs. {pp} para completar los espacios en blanco."
                if is_scaf else
                f"**Instrucciones:** Lee las págs. {pp} del libro de texto y completa los espacios en blanco."
            )
            if is_scaf and wb_str:
                body_parts.append(f"> **Banco de palabras ({wb_count} términos):** {wb_str}")
            body_parts.append(dir_line)
            body_parts.append(cloze_data["p1_student_md"])
            if blocks_on_page <= 2:
                if is_scaf:
                    body_parts.append(f"**Verificación rápida:** {q1['prompt']}\n*{q1['starter']}* ________________________________________________")
                else:
                    body_parts.append(f"**Verificación rápida:** {q1['prompt']}\n{SOLID_LINE}")
        else:
            dir_line = (
                f"**Directions:** Use the Word Bank and textbook pp. {pp} to complete the key terms below."
                if is_scaf else
                f"**Directions:** Use textbook pp. {pp} to complete the key historical terms in the passage below."
            )
            if is_scaf and wb_str:
                body_parts.append(f"> **Word Bank ({wb_count} Terms):** {wb_str}")
            body_parts.append(dir_line)
            body_parts.append(cloze_data["p1_student_md"])
            if blocks_on_page <= 2:
                if is_scaf:
                    body_parts.append(f"**Quick Check:** {q1['prompt']}\n*{q1['starter']}* ________________________________________________")
                else:
                    body_parts.append(f"**Quick Check:** {q1['prompt']}\n{SOLID_LINE}")

        student_body = sanitize_export_text("\n\n".join(p for p in body_parts if p.strip()))
        t_keys = list(cloze_data.get("keys", []))
        if blocks_on_page <= 2:
            t_keys.append(f"Quick Check: {q1['exemplar']}")
        ex_lines = [
            f"### Sec. {sec_code}: {sec_title} ({'págs.' if is_es else 'pp.'} {pp}) — {strat_label}",
            *[f"- **{k}**" for k in t_keys],
            "",
            cloze_data.get("p1_exemplar_md", ""),
        ]
        return {
            "sec_code": sec_code,
            "sec_title": sec_title,
            "printed_pages": pp,
            "strategy_name": strat_label,
            "is_scaffolded": is_scaf,
            "student_body_md": student_body,
            "teacher_body_md": sanitize_export_text("\n".join(ex_lines)),
            "keys": t_keys,
        }

    handout = build_standalone_strategy_handout(
        section_meta=s_meta,
        strategy_category=s_type,
        strategy_code=s_code,
        markdown_text=raw_md,
        is_scaffolded=is_scaf,
        lang=lang,
        selected_paragraphs=block_cfg.get("selected_paragraphs"),
        cloze_density=block_cfg.get("cloze_density", "standard"),
        only_edition="scaffolded" if is_scaf else "standard",
    )
    raw_student = handout["student_scaffolded_md" if is_scaf else "student_standard_md"]
    compact_student = _compact_markdown_for_packed_slot(raw_student, blocks_on_page=blocks_on_page)

    strat_name = handout.get("strategy_name", s_code.replace("_", " ").title())
    t_keys = list(handout.get("keys", []))
    ex_lines = [
        f"### Sec. {sec_code}: {sec_title} ({'págs.' if is_es else 'pp.'} {pp}) — {strat_name}",
        *[f"- **{k}**" for k in t_keys],
    ]
    return {
        "sec_code": sec_code,
        "sec_title": sec_title,
        "printed_pages": pp,
        "strategy_name": strat_name,
        "is_scaffolded": is_scaf,
        "student_body_md": sanitize_export_text(compact_student),
        "teacher_body_md": sanitize_export_text("\n".join(ex_lines)),
        "keys": t_keys,
    }


def build_packed_page_content(
    page_cfg: Dict[str, Any],
    footer_mode: str = "gb_01_points_stamp",
    lang: str = "en",
) -> Dict[str, Any]:
    """Compiles a single physical Letter page containing 1, 2, or 3+ stacked subsection blocks."""
    from src.curriculum.assembler import build_standalone_strategy_handout

    is_es = (lang == "es")
    blocks = get_page_blocks(page_cfg)
    if not blocks:
        return {
            "student_md": "## Empty Page\n\nNo subsections assigned to this page.",
            "teacher_md": "# Empty Page",
            "page_title": "Empty Page",
            "page_subtitle": "",
            "sec_codes": [],
        }

    page_mode = page_cfg.get("page_mode", "standalone")
    spread_side = page_cfg.get("spread_side", "left")
    n_blocks = len(blocks)

    if n_blocks == 1:
        b0 = blocks[0]
        s_meta = b0["section_meta"]
        s_type = b0.get("strategy_type", "central_idea")
        s_code = b0.get("strategy_code", "ci_01_subheading_gist")
        is_scaf = bool(b0.get("is_scaffolded", False))
        raw_md = b0.get("raw_passage_md", "") or ""
        sec_code = str(s_meta.get("section_code", "?"))

        if page_mode == "packed" and s_code == "read_06_whole_section_cloze":
            blk_out = build_compact_subsection_block(b0, blocks_on_page=1, lang=lang)
            loc_meta = get_localized_section_meta(s_meta, lang="es") if is_es else s_meta
            pp = loc_meta.get("printed_pages", "")
            sc_tag = (" *(Edición con apoyo didáctico)*" if is_es else " *(Scaffolded Support)*") if is_scaf else ""
            hdr_prefix = "Sección" if is_es else "Section"
            pg_lbl = f"págs. {pp}" if is_es else f"Textbook pp. {pp}"
            footer_tok = format_packet_footer_token(footer_mode, f"Sec. {sec_code}", lang=lang)
            std_parts = [
                f"[PACKED_PAGE_META: side={spread_side} | count=1]",
                f"## {hdr_prefix} {sec_code}: {loc_meta.get('title', '')} ({pg_lbl}){sc_tag}",
                blk_out["student_body_md"],
            ]
            if footer_tok:
                std_parts.append(footer_tok)
            std_md = sanitize_export_text("\n\n".join(std_parts))
            tch_hdr = (
                f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {blk_out['strategy_name']}"
                if is_es else
                f"# Student Exemplar & Answer Key: Sec. {sec_code} — {blk_out['strategy_name']}"
            )
            tch_md = sanitize_export_text(f"{tch_hdr}\n\n{blk_out['teacher_body_md']}")
            return {
                "student_md": std_md,
                "teacher_md": tch_md,
                "page_title": f"Sec {sec_code}",
                "page_subtitle": blk_out["strategy_name"],
                "sec_codes": [sec_code],
            }

        handout = build_standalone_strategy_handout(
            section_meta=s_meta,
            strategy_category=s_type,
            strategy_code=s_code,
            markdown_text=raw_md,
            is_scaffolded=is_scaf,
            lang=lang,
            selected_paragraphs=b0.get("selected_paragraphs"),
            cloze_density=b0.get("cloze_density", "standard"),
            only_edition="scaffolded" if is_scaf else "standard",
        )
        std_md = handout["student_scaffolded_md" if is_scaf else "student_standard_md"]
        ex_md = handout["exemplar_md"]

        footer_tok = format_packet_footer_token(footer_mode, f"Sec. {sec_code}", lang=lang)
        if not footer_tok:
            std_md = re.sub(r"(?m)^\[GRADE_BOX:[^\]]+\]\s*$", "", std_md).strip()
        else:
            std_md = re.sub(r"\[GRADE_BOX:[^\]]+\]", footer_tok, std_md)

        if page_mode == "packed":
            std_md = f"[PACKED_PAGE_META: side={spread_side} | count=1]\n\n{std_md}"

        return {
            "student_md": std_md,
            "teacher_md": ex_md,
            "page_title": f"Sec {sec_code}",
            "page_subtitle": handout.get("strategy_name", ""),
            "sec_codes": [sec_code],
        }

    compiled_blocks = [
        build_compact_subsection_block(b, blocks_on_page=n_blocks, lang=lang)
        for b in blocks
    ]

    sec_codes = [cb["sec_code"] for cb in compiled_blocks]
    first_meta = blocks[0]["section_meta"]
    last_meta = blocks[-1]["section_meta"]
    if is_es:
        first_meta = get_localized_section_meta(first_meta, lang="es")
        last_meta = get_localized_section_meta(last_meta, lang="es")

    ch_title = first_meta.get("chapter_title", f"Chapter {first_meta.get('chapter_num', '')}")
    major_sec = page_cfg.get("major_section") or get_major_section_key(first_meta)
    codes_label = ", ".join(sec_codes) if len(sec_codes) <= 2 else f"{sec_codes[0]}–{sec_codes[-1]}"
    start_p = first_meta.get("start_page", "")
    end_p = last_meta.get("end_page", "")
    pp_span = f"{start_p}–{end_p}" if (start_p and end_p and str(start_p) != str(end_p)) else str(start_p or first_meta.get("printed_pages", ""))

    all_scaf = all(cb["is_scaffolded"] for cb in compiled_blocks)
    scaf_hdr_tag = ""
    if all_scaf:
        scaf_hdr_tag = " *(Edición con apoyo didáctico)*" if is_es else " *(Scaffolded Support)*"

    if is_es:
        side_suffix = " — Parte 2" if spread_side == "right" else ""
        page_heading = f"## Secciones {codes_label}: {ch_title} (págs. {pp_span}){side_suffix}{scaf_hdr_tag}"
    else:
        side_suffix = " — Part 2" if spread_side == "right" else ""
        page_heading = f"## Sections {codes_label}: {ch_title} (pp. {pp_span}){side_suffix}{scaf_hdr_tag}"

    student_parts: List[str] = [
        f"[PACKED_PAGE_META: side={spread_side} | count={n_blocks}]",
        page_heading,
    ]
    for cb in compiled_blocks:
        safe_title = cb["sec_title"].replace("|", "-").strip()
        safe_strat = cb["strategy_name"].replace("|", "-").strip()
        ed_flag = "scaffolded" if cb["is_scaffolded"] else "standard"
        student_parts.append(
            f"[PACKED_BLOCK_START: {cb['sec_code']} | {safe_title} | {cb['printed_pages']} | {safe_strat} | {ed_flag}]\n"
            f"{cb['student_body_md']}\n"
            f"[PACKED_BLOCK_END]"
        )

    footer_tok = format_packet_footer_token(footer_mode, f"Sec. {codes_label}", lang=lang)
    if footer_tok:
        student_parts.append(footer_tok)

    student_md = sanitize_export_text("\n\n".join(student_parts))

    if is_es:
        tch_header = f"# Modelo y clave de respuestas para el docente: Secciones {codes_label} — Hoja combinada ({n_blocks} secciones)"
        tch_ref = f"**Referencia del libro:** págs. {pp_span}  |  **Sección principal:** {major_sec}  |  **Puntuación:** 100/100"
    else:
        tch_header = f"# Student Exemplar & Answer Key: Sec. {codes_label} — Multi-Section Spread ({n_blocks} Sections)"
        tch_ref = f"**Textbook Reference:** pp. {pp_span}  |  **Major Section:** {major_sec}  |  **Score:** 100/100"

    teacher_parts = [tch_header, tch_ref, ""]
    for cb in compiled_blocks:
        teacher_parts.append(cb["teacher_body_md"])
        teacher_parts.append("")
    teacher_md = sanitize_export_text("\n".join(teacher_parts))

    strat_summary = " + ".join(cb["strategy_name"] for cb in compiled_blocks)
    return {
        "student_md": student_md,
        "teacher_md": teacher_md,
        "page_title": f"Sec {codes_label}",
        "page_subtitle": strat_summary,
        "sec_codes": sec_codes,
    }


def render_front_cover_page(
    chapter_num: int,
    chapter_title: str,
    pages_config: List[Dict[str, Any]],
    cover_mode: str = "central_idea_tracker",
    lang: str = "en",
) -> str:
    """Renders the localized front cover page (with Spanish Essential Questions in 'es' mode)."""
    if cover_mode == "none":
        return ""

    is_es = (lang == "es")
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP.get("5", {}))
    default_eq = ch_std.get("essential_question", "What key historical developments shaped this era?")
    eq = get_localized_essential_question(chapter_num, default_eq, lang=lang)

    seen = set()
    sec_entries = []
    for p in pages_config:
        for blk in get_page_blocks(p):
            sm = blk.get("section_meta", {})
            if is_es:
                sm = get_localized_section_meta(sm, lang="es")
            code = str(sm.get("section_code", ""))
            if code and code not in seen:
                seen.add(code)
                sec_entries.append({
                    "code": code,
                    "title": sm.get("title", ""),
                    "pages": sm.get("printed_pages", ""),
                })

    is_dense_cover = len(sec_entries) > 8
    takeaway_cell = (
        "________________________________________________________________"
        if is_dense_cover else
        "________________________________________________________________<br>________________________________________________________________"
    )

    if is_es:
        cover_lines = [
            f"# Capítulo {chapter_num}: {chapter_title} — Cuaderno de trabajo",
            f"**Pregunta esencial del capítulo:** *{eq}*",
        ]
        if cover_mode == "score_checklist":
            cover_lines.extend([
                "**Instrucciones del cuaderno:** Completa cada actividad de las secciones y registra tus sellos de verificación o calificaciones a continuación.",
                "[CENTER_HEADING: Registro de calificaciones y verificación de secciones]",
                "| Sección # | Título de la sección y páginas | Estado / Fecha | Sello / Calificación |",
                "| :--- | :--- | :---: | :---: |",
            ])
            for s in sec_entries:
                cover_lines.append(f"| **Sec. {s['code']}** | {s['title']} *(págs. {s['pages']})* | [   /   ] | _____ / 100 |")
        else:
            cover_lines.extend([
                "**Registro de ideas centrales de la sección:** A medida que completemos cada sección, escribe tu **conclusión de la idea central en 1 oración** en la tabla. ¡Esta portada te servirá como guía de estudio al final de la unidad!",
                "[CENTER_HEADING: Registro acumulativo de ideas centrales para la guía de estudio]",
                "| Sección y páginas | Idea central en 1 oración (Guía de estudio) | Sello del docente |",
                "| :--- | :--- | :---: |",
            ])
            for s in sec_entries:
                sec_cell = (
                    f"**Sec. {s['code']}:** {s['title']} *(págs. {s['pages']})*"
                    if is_dense_cover else
                    f"**Sec. {s['code']}:** {s['title']}<br>*(págs. {s['pages']})*"
                )
                cover_lines.append(f"| {sec_cell} | {takeaway_cell} | [ SELLO ] |")
    else:
        cover_lines = [
            f"# Chapter {chapter_num}: {chapter_title} — Curriculum Packet",
            f"**Chapter Essential Question:** *{eq}*",
        ]
        if cover_mode == "score_checklist":
            cover_lines.extend([
                "**Packet Instructions:** Complete each section activity in this packet and track your completion stamps or scores below.",
                "[CENTER_HEADING: Chapter Section Completion & Score Tracker]",
                "| Section # | Section Title & Textbook Pages | Status / Completion Date | Teacher Stamp / Score |",
                "| :--- | :--- | :---: | :---: |",
            ])
            for s in sec_entries:
                cover_lines.append(f"| **Sec. {s['code']}** | {s['title']} *(pp. {s['pages']})* | [   /   ] | _____ / 100 |")
        else:
            cover_lines.extend([
                "**Chapter Central Idea Study Guide Tracker:** As we complete each section in this unit, record your **1-sentence Central Idea takeaway** in the table below. This cover page serves as your end-of-unit study guide!",
                "[CENTER_HEADING: Cumulative Central Idea Study Guide Tracker]",
                "| Section & Pages | 1-Sentence Central Idea Takeaway (Study Guide Log) | Teacher Stamp |",
                "| :--- | :--- | :---: |",
            ])
            for s in sec_entries:
                sec_cell = (
                    f"**Sec. {s['code']}:** {s['title']} *(pp. {s['pages']})*"
                    if is_dense_cover else
                    f"**Sec. {s['code']}:** {s['title']}<br>*(pp. {s['pages']})*"
                )
                cover_lines.append(f"| {sec_cell} | {takeaway_cell} | [ STAMP ] |")

    return sanitize_export_text("\n".join(cover_lines).strip())
