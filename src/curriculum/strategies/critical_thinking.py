"""Critical Thinking & Inference strategy renderers (crit_01..crit_04)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from src.curriculum.loader import NON_BLUE_SUBHEADINGS_REGEX, _build_default_inference_for_section, _table_cell_safe
from src.curriculum.registry import register_strategy
from src.i18n import t
from src.rendering.guardrails import DOTTED_LINE, SOLID_LINE


def render_critical_thinking_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    strategy_code: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders inference, problem-solution, or DOK 1-2-3 ladder strategies."""
    is_es = (lang == "es")
    inf = kb.get("inference") or _build_default_inference_for_section(section_meta, kb, lang=lang)
    subs = [
        s for s in kb.get("subheadings", [])
        if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))
    ][:2]
    sh0_name = inf.get("clue1_source") or (subs[0]["name"] if subs else (f"Sección {section_meta['section_code']}" if is_es else f"Section {section_meta['section_code']}"))
    sh1_name = inf.get("clue2_source") or (subs[-1]["name"] if len(subs) > 1 else sh0_name)

    keys: List[str] = []
    lines: List[str] = []

    if strategy_code == "crit_03_problem_solution":
        pp = section_meta.get("printed_pages", "")
        dir_prefix = f"**{t('directions_label', lang=lang)}**"
        lines = [
            f"{dir_prefix} {t('crit_prob_sol_directions', lang=lang, pages=pp)}",
            f"| {t('problem_header', lang=lang)} | {t('solution_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        sol_lbl = "Solución" if is_es else "Solution"
        sol_starter = "Para resolver o enfrentar este problema," if is_es else "To solve or address this problem,"
        prob_starter = "El problema que llevó a esta medida fue que" if is_es else "The problem that led to this action was that"

        for idx, sh in enumerate(subs, start=1):
            prob_text = _table_cell_safe(sh.get("problem") or sh.get("cause", ""))
            sol_text = _table_cell_safe(sh.get("solution") or sh.get("effect", ""))
            cite = sh.get("citation", "")
            if idx % 2 == 1:
                p_cell = _table_cell_safe(f"**{idx}. {sh['name']}:** {prob_text}")
                if is_scaffolded:
                    s_cell = f"**{sol_lbl} {idx}:** *{sol_starter}* __________________________________________________<br>______________________________________________________"
                else:
                    s_cell = f"**{sol_lbl} {idx}:**<br>______________________________________________________<br>______________________________________________________"
                keys.append(f"Row {idx} Solution ({sh['name']}): {sol_text} {cite}")
            else:
                if is_scaffolded:
                    p_cell = f"**{idx}. {sh['name']}:** *{prob_starter}* __________________________________________________<br>______________________________________________________"
                else:
                    p_cell = f"**{idx}. {sh['name']}:**<br>______________________________________________________<br>______________________________________________________"
                s_cell = _table_cell_safe(f"**{sol_lbl} {idx}:** {sol_text}")
                keys.append(f"Row {idx} Problem ({sh['name']}): {prob_text} {cite}")
            lines.append(f"| {p_cell} | {s_cell} |")

        return "\n".join(lines), keys

    if strategy_code == "crit_04_dok_questions":
        pp = section_meta.get("printed_pages", "")
        dir_prefix = f"**{t('directions_label', lang=lang)}**"
        sh0_clean = re.sub(r"\s*\([^)]*\)", "", sh0_name).strip()
        sh1_clean = re.sub(r"\s*\([^)]*\)", "", sh1_name).strip()
        dok2_q = (
            f"¿Cómo se relacionan o de qué manera los acontecimientos descritos en '{sh0_clean}' llevaron a lo que ocurrió en '{sh1_clean}'?"
            if is_es else
            f"How did the historical developments described in '{sh0_clean}' connect to or lead to what happened in '{sh1_clean}'?"
        )
        focus_q = inf.get("focus_question", "")
        menu_items = inf.get("menu_questions", [])
        if focus_q and sh0_clean not in focus_q:
            dok3_q = focus_q
        elif len(menu_items) >= 2:
            dok3_q = menu_items[1]["question"]
        elif menu_items:
            dok3_q = menu_items[0]["question"]
        else:
            dok3_q = (
                f"¿Qué acontecimiento de las páginas {pp} tuvo el impacto histórico más duradero? Defiende tu postura con evidencia específica del texto."
                if is_es else
                f"Which development on pages {pp} had the greatest lasting historical impact? Defend your claim with specific evidence from the text."
            )

        lines.append(f"{dir_prefix} {t('crit_dok_directions', lang=lang, pages=pp)}")
        lines.append("")
        lines.append("**Paso 1: Recordar e identificar hechos explícitos:**" if is_es else "**Step 1: Recall & Identify Explicit Facts:**")

        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'])}**")

        for idx, sh in enumerate(subs, start=1):
            sub_letter = chr(96 + idx)
            if is_scaffolded:
                lines.append(f"- **1{sub_letter}. {sh['name']}:** {sh['cloze_stmt']}")
            else:
                lines.append(f"- **1{sub_letter}. {sh['name']}:** *{sh['say_something_q']}*")
                lines.append(DOTTED_LINE)
            keys.append(f"DOK Level 1 Recall (1{sub_letter} — {sh['name']}): {sh['gist']} {sh['citation']}")

        lines.append("")
        if is_es:
            lines.append("**Paso 2: Habilidades y conceptos — Causa y efecto:**")
            lines.append(f"> {dok2_q}")
            if is_scaffolded:
                lines.append(f"*Los acontecimientos en {sh0_clean} influyeron en {sh1_clean} porque* ______________________________________________________")
                lines.append(SOLID_LINE)
            else:
                lines.extend([SOLID_LINE, SOLID_LINE])
        else:
            lines.append("**Step 2: Skills & Concepts — Cause & Effect:**")
            lines.append(f"> {dok2_q}")
            if is_scaffolded:
                lines.append(f"*The developments in {sh0_clean} led to {sh1_clean} because* _________________________________________________________")
                lines.append(SOLID_LINE)
            else:
                lines.extend([SOLID_LINE, SOLID_LINE])

        keys.append(f"DOK Level 2 (Skills & Concepts): {kb.get('skill_q2_a') or inf.get('exemplar_reasoning', '')}")
        lines.append("")

        if is_es:
            lines.append("**Paso 3: Pensamiento estratégico — Afirmación y evidencia del texto:**")
            lines.append(f"> {dok3_q}")
            if is_scaffolded:
                lines.append(f"- **Afirmación histórica:** *Basándome en las páginas {pp}, el acontecimiento de mayor impacto fue* ____________________________________")
                lines.append("- **Evidencia del texto:** *Esto se demuestra cuando el texto explica que* _______________________________________________________")
            else:
                lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE])
        else:
            lines.append("**Step 3: Strategic Thinking — Claim & Text Evidence:**")
            lines.append(f"> {dok3_q}")
            if is_scaffolded:
                lines.append(f"- **Historical Claim:** *Based on pages {pp}, the development with the greatest lasting impact was* ____________________________________")
                lines.append("- **Text Evidence & Reasoning:** *This is proven in the reading, which states that* _________________________________________________")
            else:
                lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE])

        keys.append(f"DOK Level 3 (Strategic Claim & Text Evidence): {inf.get('exemplar_conclusion', kb.get('exemplar_central_idea', ''))}")
        return "\n".join(lines), keys

    if strategy_code == "crit_02_read_and_infer_menu":
        lines.append(f"**{t('directions_label', lang=lang)}** {t('crit_menu_directions', lang=lang)}")
        lines.append("")
        menu_items = inf.get("menu_questions", [])
        for m in menu_items:
            lines.append(f"- [ ] **{m['lens']}:** {m['question']}")
        lines.append("")
        for m in menu_items:
            keys.append(f"{m['lens']}: {m['question']}")
    else:
        focus_q = inf.get("focus_question", "")
        lines.append(f"**{t('directions_label', lang=lang)}** {t('crit_focus_directions', lang=lang)}")
        lines.append("")
        q_label = "Pregunta clave de inferencia" if is_es else "Target Inference Question"
        lines.append(f"> **{q_label}:** {focus_q}")
        lines.append("")
        keys.append(f"Inference Question: {focus_q}")

    lines.append(f"**{t('crit_step1_label', lang=lang)}:**")
    clue_lbl = "Pista" if is_es else "Clue"
    from_lbl = "de" if is_es else "from"

    if is_scaffolded:
        h1 = inf.get("scaffolded_clue1_hint") or (f"Revisa {sh0_name}" if is_es else f"Look back at {sh0_name}")
        h2 = inf.get("scaffolded_clue2_hint") or (f"Revisa {sh1_name}" if is_es else f"Look back at {sh1_name}")
        lines.append(f"- **{clue_lbl} 1 ({h1}):**\n{DOTTED_LINE}")
        lines.append(f"- **{clue_lbl} 2 ({h2}):**\n{DOTTED_LINE}")
    else:
        lines.append(f"- **{clue_lbl} 1 ({from_lbl} {sh0_name}):**\n{DOTTED_LINE}")
        lines.append(f"- **{clue_lbl} 2 ({from_lbl} {sh1_name}):**\n{DOTTED_LINE}")

    keys.append(f"Step 1 Clues: {inf.get('exemplar_clue1', '')} | {inf.get('exemplar_clue2', '')}")
    lines.append("")

    lines.append(f"**{t('crit_step2_label', lang=lang)}:**")
    if is_scaffolded:
        r_starter = inf.get("scaffolded_reasoning_starter", "Estos hechos demuestran que" if is_es else "These details demonstrate that")
        lines.append(f"*{r_starter}* __________________________________________________________________________________")
    else:
        lines.append(f"*{t('crit_step2_prompt', lang=lang)}*")
        lines.append("........................................................................................................................................")

    keys.append(f"Step 2 Reasoning: {inf.get('exemplar_reasoning', '')}")
    lines.append("")

    lines.append(f"**{t('crit_step3_label', lang=lang)}:**")
    if is_scaffolded:
        c_starter = inf.get("scaffolded_conclusion_starter", "Basándome en la lectura, puedo inferir que" if is_es else "Based on the text, I can infer that")
        bec_word = "porque" if is_es else "because"
        lines.append(f"*{c_starter}* _________________________________________________________________________")
        lines.append(f"*{bec_word}* ____________________________________________________________________________________")
        lines.append(SOLID_LINE)
    else:
        lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE])

    keys.append(f"Step 3 Conclusion: {inf.get('exemplar_conclusion', '')}")
    return "\n".join(lines), keys


@register_strategy("crit_01_read_and_infer_focus", category="critical_thinking", standard="CCSS RH.6-8.1", height_units=(10.5, 11.5))
@register_strategy("crit_02_read_and_infer_menu", category="critical_thinking", standard="CCSS RH.6-8.1", height_units=(11.5, 12.5))
@register_strategy("crit_03_problem_solution", category="critical_thinking", standard="CCSS RH.6-8.5", height_units=(9.2, 9.8))
@register_strategy("crit_04_dok_questions", category="critical_thinking", standard="CCSS RH.6-8.1", height_units=(12.5, 13.5))
def _handle_critical_thinking(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_critical_thinking_component(
        ctx["section_meta"], ctx["kb"], ctx["strategy_code"], ctx["is_scaffolded"], lang=ctx["lang"]
    )
