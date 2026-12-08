"""Reading Organizer strategy renderers (read_01..read_05, ro_02)."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from src.curriculum.loader import NON_BLUE_SUBHEADINGS_REGEX, _clean_word_truncate, _table_cell_safe
from src.curriculum.registry import register_strategy
from src.i18n import t
from src.rendering.guardrails import SOLID_LINE
from src.strategy_bank import READING_MODES, get_strategy_by_code


def _normalize_perspectives(persp: Any, lang: str = "en") -> Dict[str, str]:
    """Normalizes dict or legacy list perspective definitions into side_a/side_b fields."""
    is_es = (lang == "es")
    default_a = "Perspectiva A" if is_es else "Perspective A"
    default_b = "Perspectiva B" if is_es else "Perspective B"
    if isinstance(persp, dict):
        return {
            "side_a_label": str(persp.get("side_a_label") or default_a),
            "side_a_point": str(persp.get("side_a_point") or ""),
            "side_b_label": str(persp.get("side_b_label") or default_b),
            "side_b_point": str(persp.get("side_b_point") or ""),
        }
    if isinstance(persp, list) and len(persp) >= 2:
        p0 = persp[0] if isinstance(persp[0], dict) else {}
        p1 = persp[1] if isinstance(persp[1], dict) else {}
        c0 = f" {p0['citation']}" if p0.get("citation") else ""
        c1 = f" {p1['citation']}" if p1.get("citation") else ""
        return {
            "side_a_label": str(p0.get("group") or p0.get("label") or default_a),
            "side_a_point": f"{p0.get('stance') or p0.get('point') or ''}{c0}".strip(),
            "side_b_label": str(p1.get("group") or p1.get("label") or default_b),
            "side_b_point": f"{p1.get('stance') or p1.get('point') or ''}{c1}".strip(),
        }
    return {
        "side_a_label": default_a,
        "side_a_point": "",
        "side_b_label": default_b,
        "side_b_point": "",
    }


def render_reading_organizer_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    read_code: str,
    reading_mode_code: str,
    is_scaffolded: bool,
    custom_prefix: str = "",
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders the active reading organizer for the section."""
    is_es = (lang == "es")
    rm_obj = get_strategy_by_code(READING_MODES, reading_mode_code)
    if reading_mode_code == "mode_custom_other" and custom_prefix.strip():
        prefix = custom_prefix.strip()
    elif is_es:
        prefix = "A medida que leemos cada subtítulo,"
    else:
        prefix = rm_obj.get("directions_prefix", "As we read each subheading,")

    subs = [
        s for s in kb.get("subheadings", [])
        if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))
    ][:2]
    keys: List[str] = []
    pp = section_meta["printed_pages"]
    dir_prefix = f"**{t('directions_label', lang=lang)}**"

    if read_code in ("read_01_cause_effect", "ro_02_multi_section_cause_effect"):
        lines = [
            f"{dir_prefix} {t('cause_effect_directions', lang=lang, prefix=prefix, pages=pp)}",
            f"| {t('cause_header', lang=lang)} | {t('effect_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        eff_lbl = "Efecto" if is_es else "Effect"
        res_lbl = "Como resultado," if is_es else "As a result,"
        bec_lbl = "Porque" if is_es else "Because"
        for idx, sh in enumerate(subs, start=1):
            if idx % 2 == 1:
                c_cell = _table_cell_safe(f"**{idx}. {sh['name']}:** {sh['cause']}")
                if is_scaffolded:
                    e_cell = f"**{eff_lbl} {idx}:** *{res_lbl}* __________________________________________________<br>______________________________________________________"
                else:
                    e_cell = f"**{eff_lbl} {idx}:**<br>______________________________________________________<br>______________________________________________________"
                keys.append(f"Row {idx} Effect ({sh['name']}): {sh['effect']} {sh['citation']}")
            else:
                if is_scaffolded:
                    c_cell = f"**{idx}. {sh['name']}:** *{bec_lbl}* __________________________________________________<br>______________________________________________________"
                else:
                    c_cell = f"**{idx}. {sh['name']}:**<br>______________________________________________________<br>______________________________________________________"
                e_cell = _table_cell_safe(f"**{eff_lbl} {idx}:** {sh['effect']}")
                keys.append(f"Row {idx} Cause ({sh['name']}): {sh['cause']} {sh['citation']}")
            lines.append(f"| {c_cell} | {e_cell} |")
        return "\n".join(lines), keys

    if read_code == "read_04_sequence_timeline":
        step_header = "Paso y subtítulo" if is_es else "Step & Subheading Locator"
        lines = [
            f"{dir_prefix} {t('sequence_directions', lang=lang, prefix=prefix, pages=pp)}",
            f"| {step_header} | {t('sequence_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        step_lbl = "Paso" if is_es else "Step"
        for idx, sh in enumerate(subs, start=1):
            if is_scaffolded:
                starter = _clean_word_truncate(sh["gist"], 42)
                body_cell = _table_cell_safe(f"*{starter}* ______________________________________________________<br>______________________________________________________")
            else:
                body_cell = "______________________________________________________________________<br>______________________________________________________________________"
            sh_label = _table_cell_safe(f"{step_lbl} {idx}: {sh['name']}")
            lines.append(f"| **{sh_label}** | {body_cell} |")
            keys.append(f"Step {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        return "\n".join(lines), keys

    if read_code == "read_05_compare_perspectives":
        persp = _normalize_perspectives(kb.get("perspectives"), lang=lang)
        side_a_tag = "LADO A" if is_es else "SIDE A"
        side_b_tag = "LADO B" if is_es else "SIDE B"
        sub_prompt = _table_cell_safe(t("perspectives_header", lang=lang, pages=pp))
        side_a_lbl = _table_cell_safe(f"{side_a_tag}: {persp['side_a_label']}")
        side_b_lbl = _table_cell_safe(f"{side_b_tag}: {persp['side_b_label']}")
        lines = [
            f"{dir_prefix} {t('perspectives_directions', lang=lang, prefix=prefix, code=section_meta['section_code'], pages=pp)}",
            "[DUAL_PERSPECTIVES_START]",
            f"[SIDE_A_LABEL: {side_a_lbl}]",
            f"[SIDE_A_SUBTITLE: {sub_prompt}]",
        ]
        if is_scaffolded and persp["side_a_point"]:
            starter_a = _table_cell_safe(_clean_word_truncate(persp["side_a_point"], 48))
            lines.append(f"[SIDE_A_STARTER: {starter_a}...]")
            lines.append("[SIDE_A_LINES: 3]")
        else:
            lines.append("[SIDE_A_LINES: 4]")

        lines.extend([
            f"[SIDE_B_LABEL: {side_b_lbl}]",
            f"[SIDE_B_SUBTITLE: {sub_prompt}]",
        ])
        if is_scaffolded and persp["side_b_point"]:
            starter_b = _table_cell_safe(_clean_word_truncate(persp["side_b_point"], 48))
            lines.append(f"[SIDE_B_STARTER: {starter_b}...]")
            lines.append("[SIDE_B_LINES: 3]")
        else:
            lines.append("[SIDE_B_LINES: 4]")
        lines.append("[DUAL_PERSPECTIVES_END]")

        keys.append(f"{side_a_tag} ({persp['side_a_label']}): {persp['side_a_point']}")
        keys.append(f"{side_b_tag} ({persp['side_b_label']}): {persp['side_b_point']}")
        return "\n".join(lines), keys

    if read_code == "read_03_cloze_guided":
        lines = [f"{dir_prefix} {t('cloze_directions', lang=lang, prefix=prefix, pages=pp)}"]
        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'])}**")
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"**{idx}. {sh['name']}:** {sh['cloze_stmt']}")
            keys.append(f"Cloze {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        return "\n".join(lines), keys

    if read_code == "read_06_whole_section_cloze":
        from src.curriculum.loader import read_markdown_cached
        from src.curriculum.strategies.cloze import build_whole_section_cloze_content

        raw_md = kb.get("_raw_markdown", "") or read_markdown_cached(section_meta.get("md_file", ""))
        cloze_data = build_whole_section_cloze_content(section_meta, kb, markdown_text=raw_md, lang=lang)
        lines = [
            f"{dir_prefix} {t('cloze_whole_section_directions_scaf' if is_scaffolded else 'cloze_whole_section_directions_std', lang=lang, prefix=prefix, pages=pp)}",
        ]
        if is_scaffolded and cloze_data.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(cloze_data['word_bank'])}**")
        lines.append(cloze_data["p1_student_md"])
        return "\n".join(lines), cloze_data["keys"]

    # Default: read_02_say_something
    lines = [f"{dir_prefix} {t('say_something_directions', lang=lang, prefix=prefix)}"]
    for idx, sh in enumerate(subs, start=1):
        lines.append(f"**{idx}. {sh['name']}** — *{sh['say_something_q']}*")
        if is_scaffolded:
            starter = _clean_word_truncate(sh["gist"], 40)
            s_lbl = "Inicio de oración:" if is_es else "Sentence Starter:"
            lines.append(f"*{s_lbl} {starter}* _________________________________________________________")
            lines.append(SOLID_LINE)
        else:
            lines.append(SOLID_LINE)
            lines.append(SOLID_LINE)
        keys.append(f"{idx}. {sh['name']}: {sh['gist']} {sh['citation']}")
    return "\n".join(lines), keys


@register_strategy("read_01_cause_effect", category="reading_organizer", standard="CCSS RH.6-8.5", height_units=(9.0, 9.6))
@register_strategy("ro_02_multi_section_cause_effect", category="reading_organizer", standard="CCSS RH.6-8.5", height_units=(9.5, 10.2))
def _handle_read_01(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], ctx["strategy_code"], "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("read_02_say_something", category="reading_organizer", standard="CCSS RH.6-8.1", height_units=(9.0, 9.6))
def _handle_read_02(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], "read_02_say_something", "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("read_03_cloze_guided", category="reading_organizer", standard="CCSS RH.6-8.4", height_units=(8.2, 9.2))
def _handle_read_03(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], "read_03_cloze_guided", "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("read_04_sequence_timeline", category="reading_organizer", standard="CCSS RH.6-8.3", height_units=(9.0, 9.6))
def _handle_read_04(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], "read_04_sequence_timeline", "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("read_05_compare_perspectives", category="reading_organizer", standard="CCSS RH.6-8.6", height_units=(9.2, 9.8))
def _handle_read_05(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], "read_05_compare_perspectives", "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )
