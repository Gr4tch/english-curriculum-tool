"""Central Idea & Anti-Copycat strategy renderers (ci_01..ci_04, pmi_01..pmi_03)."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from src.curriculum.loader import NON_BLUE_SUBHEADINGS_REGEX, _clean_word_truncate
from src.curriculum.registry import register_strategy
from src.i18n import t
from src.rendering.guardrails import DOTTED_LINE, SOLID_LINE


def render_central_idea_and_anti_copycat_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    ci_code: str,
    pmi_code: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """
    Renders the Central Idea Synthesis block combined with the selected Anti-Copycat Mode
    so students never copy the textbook's printed MAIN IDEA verbatim.
    """
    is_es = (lang == "es")
    printed_mi = kb.get("printed_main_idea", "")
    subs = [
        s for s in kb.get("subheadings", [])
        if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))
    ][:2]
    lines: List[str] = []
    keys: List[str] = []
    pp = section_meta["printed_pages"]

    if pmi_code == "pmi_01_prove_it":
        lines.extend([
            f"> **{t('prove_it_header', lang=lang, page=section_meta['start_page'])}** *\"{printed_mi}\"*",
            "",
        ])
    elif pmi_code == "pmi_03_upgrade_it":
        u_lbl = "Idea principal básica del libro de texto" if is_es else "Textbook Basic Main Idea"
        pg_lbl = f"pág. {section_meta['start_page']}" if is_es else f"p. {section_meta['start_page']}"
        lines.extend([
            f"> **{u_lbl} ({pg_lbl}):** *\"{printed_mi}\"*",
            "",
        ])

    dir_prefix = f"**{t('directions_label', lang=lang)}**"
    if ci_code == "ci_01_subheading_gist":
        lines.append(f"{dir_prefix} {t('subheading_gist_directions', lang=lang)}")
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"- **{t('gist_label', lang=lang, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
            keys.append(f"Subheading {idx} Gist ({sh['name']}): {sh['gist']} {sh['citation']}")
        if is_scaffolded:
            lines.append(f"**{t('whole_section_ci_scaf_label', lang=lang)}** *{kb['scaffolded_central_idea_stem']}*")
        else:
            lines.append(f"**{t('whole_section_ci_label', lang=lang)}**")
            lines.append(SOLID_LINE)
            lines.append(SOLID_LINE)
        keys.append(f"Whole-Section Central Idea Exemplar: {kb['exemplar_central_idea']}")

    elif ci_code == "ci_02_box_and_bullets":
        if pmi_code == "pmi_01_prove_it":
            p_lbl = "Idea principal del libro a demostrar:" if is_es else "Textbook Main Idea to Prove:"
            box_prompt = f"**{p_lbl}** *{printed_mi}*"
        elif is_scaffolded:
            c_lbl = "Afirmación de la idea central:" if is_es else "Central Idea Claim:"
            box_prompt = f"**{c_lbl}** *{kb['scaffolded_central_idea_stem']}*"
        else:
            box_prompt = f"**{t('box_bullets_claim_prompt', lang=lang, pages=pp)}**<br>{SOLID_LINE}<br>{SOLID_LINE}"

        lines.extend([
            "",
            f"| {t('box_bullets_table_header', lang=lang)} |",
            "| :--- |",
            f"| {box_prompt} |",
            "",
        ])
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"- **{t('box_bullets_evidence_label', lang=lang, idx=idx, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
            keys.append(f"Bullet {idx} Evidence ({sh['name']}): {sh['gist']} {sh['citation']}")
        keys.insert(0, f"Box & Bullets Central Idea Exemplar: {kb['exemplar_central_idea']}")

    elif ci_code == "ci_04_cer_paragraph":
        lines.append(f"{dir_prefix} {t('cer_directions', lang=lang, pages=pp)}")
        if is_scaffolded:
            c_tag = "AFIRMACIÓN (Idea central):" if is_es else "CLAIM (Central Idea):"
            lines.append(f"- **{c_tag}** *{kb['scaffolded_central_idea_stem']}*")
            lines.append(f"- **{t('cer_evidence_label', lang=lang, pages=pp)}** *{t('cer_evidence_starter', lang=lang, page=section_meta['start_page'])}* _________________________________________________________")
            lines.append(f"- **{t('cer_reasoning_label', lang=lang)}** *{t('cer_reasoning_starter', lang=lang)}* _________________________________________________________")
        else:
            lines.append(f"- **{t('cer_claim_label', lang=lang)}**\n{SOLID_LINE}")
            lines.append(f"- **{t('cer_evidence_label', lang=lang, pages=pp)}**\n{SOLID_LINE}\n{SOLID_LINE}")
            lines.append(f"- **{t('cer_reasoning_label', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}")
        keys.append(f"CER Claim Exemplar: {kb['exemplar_central_idea']}")
        if subs:
            ev_summary = "; ".join(f"{s['gist']} {s['citation']}" for s in subs)
        else:
            ev_summary = f"{printed_mi} [pp. {pp}]"
        keys.append(f"CER Evidence & Reasoning: {ev_summary}")

    else:
        if pmi_code == "pmi_01_prove_it":
            pmi1_hdr = "**Instrucciones (Demostrar la idea):**" if is_es else "**Directions (Prove It!):**"
            lines.append(f"{pmi1_hdr} {t('prove_it_directions', lang=lang)}")
            if is_scaffolded and kb.get("word_bank"):
                lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:4])}**")
            for idx, sh in enumerate(subs, start=1):
                if is_scaffolded:
                    starter = _clean_word_truncate(sh.get("gist", ""), 38)
                    s_lbl = "Evidencia:" if is_es else "Evidence:"
                    lines.append(f"- **{t('prove_it_label', lang=lang, idx=idx, name=sh['name'])}**\n*{s_lbl} {starter}* _________________________________________________________")
                else:
                    lines.append(f"- **{t('prove_it_label', lang=lang, idx=idx, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
                keys.append(f"Proof {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        elif pmi_code == "pmi_02_subheading_focus":
            pmi2_dir = (
                "**Instrucciones (Enfoque por subtítulo):** El libro de texto imprimió solo una oración básica para toda la sección. Expresa la idea central de cada subtítulo en tus propias palabras y luego combínalas:"
                if is_es else
                "**Directions (Subheading Focus):** The textbook printed only 1 basic sentence for the whole section. State the central idea of each subheading in your own words, then combine them:"
            )
            lines.append(pmi2_dir)
            if is_scaffolded and kb.get("word_bank"):
                lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:4])}**")
            for idx, sh in enumerate(subs, start=1):
                c_lbl = f"Idea central para {sh['name']}:" if is_es else f"Central Idea for {sh['name']}:"
                if is_scaffolded:
                    starter = _clean_word_truncate(sh.get("gist", ""), 38)
                    s_lbl = "Inicio:" if is_es else "Starter:"
                    lines.append(f"- **{c_lbl}**\n*{s_lbl} {starter}* _________________________________________________________")
                else:
                    lines.append(f"- **{c_lbl}**\n{SOLID_LINE}\n{SOLID_LINE}")
                keys.append(f"Subheading {idx} Central Idea ({sh['name']}): {sh['gist']} {sh['citation']}")
            con_lbl = "**Conexión de toda la sección:**" if is_es else "**Whole-Section Connection:**"
            lines.append(con_lbl)
            if is_scaffolded:
                lines.append(f"*{kb['scaffolded_central_idea_stem']}*")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        elif pmi_code == "pmi_03_upgrade_it":
            pmi3_dir = (
                f"**Instrucciones (Ampliar la afirmación histórica):** Amplía la oración básica del libro de texto anterior convirtiéndola en una afirmación histórica detallada de 8.º grado que nombre las leyes específicas, los personajes históricos y las consecuencias de las páginas {pp}:"
                if is_es else
                f"**Directions (Upgrade the Claim):** Upgrade the textbook's basic 5th-grade sentence above into a detailed 8th-grade historical claim that names the specific events, figures, and consequences from pages {pp}:"
            )
            lines.append(pmi3_dir)
            if is_scaffolded:
                if kb.get("word_bank"):
                    wb_lbl = "Términos clave a incluir:" if is_es else "Key Terms to Include:"
                    lines.append(f"*{wb_lbl}* **{', '.join(kb['word_bank'][:4])}**")
                lines.append(f"*{kb['scaffolded_central_idea_stem']}*")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        else:
            wsw_hdr = (
                "**Instrucciones ('¿Qué ocurrió? + ¿Qué importancia tuvo?'):**"
                if is_es else
                "**Directions ('What Happened? + So What?'):**"
            )
            lines.append(f"{wsw_hdr} {t('what_so_what_directions', lang=lang, code=section_meta['section_code'])}")
            if is_scaffolded:
                if kb.get("word_bank"):
                    wb_lbl = "Términos clave a incluir:" if is_es else "Key Terms to Include:"
                    lines.append(f"*{wb_lbl}* **{', '.join(kb['word_bank'][:4])}**")
                lines.append(f"*{kb['scaffolded_central_idea_stem']}*")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        keys.append(f"Central Idea ('What + So What' / Upgraded Main Idea): {kb['exemplar_central_idea']}")

    return "\n".join(lines), keys


@register_strategy("ci_01_subheading_gist", category="central_idea", standard="CCSS RH.6-8.2", height_units=(10.5, 11.2))
def _handle_ci_01(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "ci_01_subheading_gist", "pmi_none", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("ci_02_box_and_bullets", category="central_idea", standard="CCSS RH.6-8.2", height_units=(10.5, 11.2))
def _handle_ci_02(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "ci_02_box_and_bullets", "pmi_none", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("ci_03_what_so_what", category="central_idea", standard="CCSS RH.6-8.2", height_units=(8.5, 9.6))
def _handle_ci_03(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "ci_03_what_so_what", "pmi_none", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("ci_04_cer_paragraph", category="central_idea", standard="CCSS RH.6-8.2", height_units=(9.5, 10.6))
def _handle_ci_04(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "ci_04_cer_paragraph", "pmi_none", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("pmi_01_prove_it", category="anti_copycat", standard="CCSS RH.6-8.1", height_units=(10.5, 11.5))
def _handle_pmi_01(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "pmi_01_prove_it", "pmi_01_prove_it", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("pmi_02_subheading_focus", category="anti_copycat", standard="CCSS RH.6-8.2", height_units=(10.5, 11.5))
def _handle_pmi_02(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "pmi_02_subheading_focus", "pmi_02_subheading_focus", ctx["is_scaffolded"], lang=ctx["lang"]
    )


@register_strategy("pmi_03_upgrade_it", category="anti_copycat", standard="CCSS RH.6-8.2", height_units=(9.5, 10.5))
def _handle_pmi_03(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_central_idea_and_anti_copycat_component(
        ctx["section_meta"], ctx["kb"], "pmi_03_upgrade_it", "pmi_03_upgrade_it", ctx["is_scaffolded"], lang=ctx["lang"]
    )
