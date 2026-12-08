"""
Pure Markdown/HTML curriculum packet and standalone worksheet assembler.
Decoupled from Chromium PDF compilation so previews render instantaneously.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

# Import strategy modules so all 24 strategies register into the registry
import src.curriculum.strategies.central_idea  # noqa: F401
import src.curriculum.strategies.cloze  # noqa: F401
import src.curriculum.strategies.critical_thinking  # noqa: F401
import src.curriculum.strategies.reading  # noqa: F401
import src.curriculum.strategies.twr  # noqa: F401
import src.curriculum.strategies.vocab_assessment  # noqa: F401
from src.curriculum.loader import (
    NON_BLUE_SUBHEADINGS_REGEX,
    _clean_word_truncate,
    _table_cell_safe,
    build_dynamic_section_knowledge,
    read_markdown_cached,
)
from src.curriculum.packing import (
    build_packed_page_content,
    format_packet_footer_token,
    get_page_blocks,
    render_front_cover_page,
)
from src.curriculum.registry import get_strategy_handler, get_strategy_spec
from src.curriculum.strategies.central_idea import render_central_idea_and_anti_copycat_component
from src.curriculum.strategies.cloze import (
    build_whole_section_cloze_content,
    get_section_comprehension_questions,
)
from src.curriculum.strategies.reading import render_reading_organizer_component
from src.curriculum.strategies.twr import render_builtin_questions_and_optional_twr
from src.curriculum.strategies.vocab_assessment import render_vocab_component
from src.i18n import get_localized_section_meta, get_localized_strategy_name, t
from src.rendering.guardrails import (
    SOLID_LINE,
    enforce_page_budget_guardrail,
    sanitize_export_text,
)
from src.rendering.markdown_to_html import format_booklet_for_web
from src.strategy_bank import (
    CENTRAL_IDEA_STRATEGIES,
    CRITICAL_THINKING_STRATEGIES,
    OPTIONAL_TWR_STRATEGIES,
    PRINTED_MAIN_IDEA_MODES,
    READING_ORGANIZERS,
    get_strategy_by_code,
)


def _lookup_strategy_name(strategy_code: str, strategy_category: str) -> str:
    if strategy_code == "vocab_deep_dive":
        return "Vocabulary Practice"
    if strategy_code == "section_assessment":
        return "Section Assessment"
    pools = {
        "central_idea": CENTRAL_IDEA_STRATEGIES,
        "reading_organizer": READING_ORGANIZERS,
        "anti_copycat": PRINTED_MAIN_IDEA_MODES,
        "twr": OPTIONAL_TWR_STRATEGIES,
        "critical_thinking": CRITICAL_THINKING_STRATEGIES,
    }
    pool = pools.get(strategy_category, CENTRAL_IDEA_STRATEGIES)
    obj = get_strategy_by_code(pool, strategy_code)
    return obj.get("name", strategy_code.replace("_", " ").title()) if obj else strategy_code.replace("_", " ").title()


def build_standalone_strategy_handout(
    section_meta: Dict[str, Any],
    strategy_category: str,
    strategy_code: str,
    markdown_text: str = "",
    is_scaffolded: bool = False,
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
    cloze_density: str = "standard",
    only_edition: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Builds a focused, single-strategy standalone student worksheet and authentic student exemplar
    grounded in the selected section spread.
    """
    is_es = (lang == "es")
    if is_es:
        section_meta = get_localized_section_meta(section_meta, lang="es")

    if (not markdown_text or is_es) and section_meta.get("md_file"):
        markdown_text = read_markdown_cached(section_meta["md_file"])

    kb = build_dynamic_section_knowledge(section_meta, markdown_text, lang=lang)
    ch_num = section_meta["chapter_num"]
    sec_code = str(section_meta["section_code"])
    sec_title = section_meta["title"]
    pp = section_meta["printed_pages"]

    if strategy_code.startswith("crit_"):
        strategy_category = "critical_thinking"
    elif strategy_code.startswith("ci_"):
        strategy_category = "central_idea"
    elif strategy_code.startswith(("read_", "ro_")):
        strategy_category = "reading_organizer"
    elif strategy_code.startswith(("pmi_", "mode_")):
        strategy_category = "anti_copycat"
    elif strategy_code.startswith("twr_"):
        strategy_category = "twr"

    if strategy_code == "read_06_whole_section_cloze":
        s_obj = get_strategy_by_code(READING_ORGANIZERS, strategy_code)
        std_code = "CCSS RH.6-8.1 / RH.6-8.2"
        cloze_data = build_whole_section_cloze_content(
            section_meta,
            kb,
            markdown_text=markdown_text,
            lang=lang,
            selected_paragraphs=selected_paragraphs,
            cloze_density=cloze_density,
        )
        keys = list(cloze_data["keys"])
        comp_qs = cloze_data.get("comp_qs") or get_section_comprehension_questions(
            section_meta, kb, lang=lang, selected_paragraphs=selected_paragraphs
        )
        q1, q2 = comp_qs["q1"], comp_qs["q2"]
        is_single_page = cloze_data.get("is_single_page", False)
        is_intensive = (cloze_density.lower() == "intensive")

        if is_intensive:
            clean_strat_focus = "Whole-Section CLOZE Reading (Intensive — 40 Blanks)"
            localized_strat_focus = "Lectura CLOZE de toda la sección (Intensiva — 40 espacios)" if is_es else clean_strat_focus
        else:
            clean_strat_focus = "Whole-Section CLOZE Reading (Standard — 20 Blanks)"
            localized_strat_focus = "Lectura CLOZE de toda la sección (Estándar — 20 espacios)" if is_es else clean_strat_focus

        localized_strat_name = get_localized_strategy_name(s_obj["name"], lang=lang)
        word_bank_str = ", ".join(cloze_data["word_bank"])
        p1_dir_std = t("cloze_whole_section_directions_std", lang=lang, prefix="", pages=pp).strip()
        p1_dir_scaf = t("cloze_whole_section_directions_scaf", lang=lang, prefix="", pages=pp).strip()
        if p1_dir_std:
            p1_dir_std = p1_dir_std[0].upper() + p1_dir_std[1:]
        if p1_dir_scaf:
            p1_dir_scaf = p1_dir_scaf[0].upper() + p1_dir_scaf[1:]

        if is_es:
            std_q_blocks = [
                "### Preguntas de comprensión de la sección", "",
                f"1. **{q1['prompt']}**", SOLID_LINE, SOLID_LINE, "",
                f"2. **{q2['prompt']}**", SOLID_LINE, SOLID_LINE,
            ]
            scaf_q_blocks = [
                "### Preguntas de comprensión de la sección *(Edición con apoyo didáctico)*", "",
                f"1. **{q1['prompt']}** *{q1['hint']}*",
                f"*{q1['starter']}* ________________________________________________", SOLID_LINE, "",
                f"2. **{q2['prompt']}** *{q2['hint']}*",
                f"*{q2['starter']}* ________________________________________________", SOLID_LINE,
            ]
        else:
            std_q_blocks = [
                "### Section Comprehension Questions", "",
                f"1. **{q1['prompt']}**", SOLID_LINE, SOLID_LINE, "",
                f"2. **{q2['prompt']}**", SOLID_LINE, SOLID_LINE,
            ]
            scaf_q_blocks = [
                "### Section Comprehension Questions *(Scaffolded Support)*", "",
                f"1. **{q1['prompt']}** *{q1['hint']}*",
                f"*{q1['starter']}* ________________________________________________", SOLID_LINE, "",
                f"2. **{q2['prompt']}** *{q2['hint']}*",
                f"*{q2['starter']}* ________________________________________________", SOLID_LINE,
            ]

        p1_wb_str = ", ".join(cloze_data.get("p1_word_bank") or cloze_data["word_bank"])
        p2_wb_str = ", ".join(cloze_data.get("p2_word_bank") or cloze_data["word_bank"])
        p1_wb_cnt = len(cloze_data.get("p1_word_bank") or cloze_data["word_bank"])
        p2_wb_cnt = len(cloze_data.get("p2_word_bank") or cloze_data["word_bank"])

        if is_single_page:
            if is_es:
                std_p1_blocks = [f"## Sección {sec_code}: {sec_title} (págs. {pp})", f"> **Enfoque de la estrategia:** {localized_strat_focus}", p1_dir_std, cloze_data["p1_student_md"], *std_q_blocks, f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
                scaf_p1_blocks = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)*", f"> **Enfoque de la estrategia:** {localized_strat_focus}", f"> **Banco de palabras ({len(cloze_data['word_bank'])} términos):** {word_bank_str}", p1_dir_scaf, cloze_data["p1_student_md"], *scaf_q_blocks, f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
            else:
                std_p1_blocks = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp})", f"> **Strategy Focus:** {clean_strat_focus}", p1_dir_std, cloze_data["p1_student_md"], *std_q_blocks, f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
                scaf_p1_blocks = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)*", f"> **Strategy Focus:** {clean_strat_focus}", f"> **Word Bank ({len(cloze_data['word_bank'])} Terms):** {word_bank_str}", p1_dir_scaf, cloze_data["p1_student_md"], *scaf_q_blocks, f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
            fitted_std, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in std_p1_blocks if b.strip())), target_pages=1)
            fitted_scaf, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in scaf_p1_blocks if b.strip())), target_pages=1)
        else:
            if is_es:
                std_p1 = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 1", f"> **Enfoque de la estrategia:** {localized_strat_focus}", p1_dir_std, cloze_data["p1_student_md"], f"[GRADE_BOX: Sec {sec_code} (Pág. 1)   _____/50]"]
                std_p2 = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 2", cloze_data["p2_student_md"], *std_q_blocks, f"[GRADE_BOX: Sec {sec_code} (Pág. 2)   _____/50]"]
                scaf_p1 = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)* — Parte 1", f"> **Enfoque de la estrategia:** {localized_strat_focus}", f"> **Banco de palabras — Parte 1 ({p1_wb_cnt} términos):** {p1_wb_str}", p1_dir_scaf, cloze_data["p1_student_md"], f"[GRADE_BOX: Sec {sec_code} (Pág. 1)   _____/50]"]
                scaf_p2 = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)* — Parte 2", f"> **Banco de palabras — Parte 2 ({p2_wb_cnt} términos):** {p2_wb_str}", cloze_data["p2_student_md"], *scaf_q_blocks, f"[GRADE_BOX: Sec {sec_code} (Pág. 2)   _____/50]"]
            else:
                std_p1 = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) — Part 1", f"> **Strategy Focus:** {clean_strat_focus}", p1_dir_std, cloze_data["p1_student_md"], f"[GRADE_BOX: Sec {sec_code} (Page 1)   _____/50]"]
                std_p2 = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) — Part 2", cloze_data["p2_student_md"], *std_q_blocks, f"[GRADE_BOX: Sec {sec_code} (Page 2)   _____/50]"]
                scaf_p1 = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)* — Part 1", f"> **Strategy Focus:** {clean_strat_focus}", f"> **Word Bank — Part 1 ({p1_wb_cnt} Terms):** {p1_wb_str}", p1_dir_scaf, cloze_data["p1_student_md"], f"[GRADE_BOX: Sec {sec_code} (Page 1)   _____/50]"]
                scaf_p2 = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)* — Part 2", f"> **Word Bank — Part 2 ({p2_wb_cnt} Terms):** {p2_wb_str}", cloze_data["p2_student_md"], *scaf_q_blocks, f"[GRADE_BOX: Sec {sec_code} (Page 2)   _____/50]"]

            sp1, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in std_p1 if b.strip())), target_pages=1)
            sp2, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in std_p2 if b.strip())), target_pages=1)
            fitted_std = f"{sp1}\n\n[PAGE_BREAK]\n\n{sp2}"
            scp1, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in scaf_p1 if b.strip())), target_pages=1)
            scp2, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in scaf_p2 if b.strip())), target_pages=1)
            fitted_scaf = f"{scp1}\n\n[PAGE_BREAK]\n\n{scp2}"

        if is_es:
            ex_blocks = [
                f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {localized_strat_name}",
                f"**Referencia del libro:** págs. {pp}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100",
                "", "### Respuesta modelo auténtica de estudiante de 8.º grado",
                f"> *Muestra de respuesta del estudiante para la Sección {sec_code}:*",
                "", cloze_data["p1_exemplar_md"],
            ]
            if not is_single_page and cloze_data.get("p2_exemplar_md"):
                ex_blocks.extend(["", cloze_data["p2_exemplar_md"]])
            ex_blocks.extend(["", "### Clave de respuestas (Preguntas de comprensión)", f"- **Pregunta 1:** {q1['exemplar']}", f"- **Pregunta 2:** {q2['exemplar']}"])
        else:
            ex_blocks = [
                f"# Student Exemplar & Answer Key: Sec. {sec_code} — {s_obj['name']}",
                f"**Textbook Reference:** pp. {pp}  |  **Target Standard:** {std_code}  |  **Score:** 100/100",
                "", "### Authentic 8th-Grade Student Model Response",
                f"> *Student Response Sample for Section {sec_code}:*",
                "", cloze_data["p1_exemplar_md"],
            ]
            if not is_single_page and cloze_data.get("p2_exemplar_md"):
                ex_blocks.extend(["", cloze_data["p2_exemplar_md"]])
            ex_blocks.extend(["", "### Answer Key (Comprehension Questions)", f"- **Question 1:** {q1['exemplar']}", f"- **Question 2:** {q2['exemplar']}"])

        keys.extend([f"Comprehension Q1: {q1['exemplar']}", f"Comprehension Q2: {q2['exemplar']}"])
        return {
            "student_standard_md": fitted_std,
            "student_scaffolded_md": fitted_scaf,
            "exemplar_md": sanitize_export_text("\n\n".join(ex_blocks)),
            "strategy_name": localized_strat_name,
            "standard_code": std_code,
            "section_code": sec_code,
            "section_title": sec_title,
            "printed_pages": pp,
            "chapter_num": ch_num,
            "keys": keys,
            "lang": lang,
        }

    # Registry dispatch for all other 23 strategies
    spec = get_strategy_spec(strategy_code)
    handler = get_strategy_handler(strategy_code)
    std_code = spec.standard if spec else "CCSS RH.6-8.2"
    strategy_name = _lookup_strategy_name(strategy_code, strategy_category)
    clean_strat_focus = strategy_name.replace("Optional TWR: ", "").replace("TWR: ", "").strip()
    localized_strat_name = get_localized_strategy_name(strategy_name, lang=lang)
    localized_strat_focus = get_localized_strategy_name(clean_strat_focus, lang=lang)

    comp_md_std, comp_md_scaf, keys = "", "", []
    if handler is not None:
        if only_edition != "scaffolded":
            comp_md_std, keys = handler({
                "section_meta": section_meta, "kb": kb, "markdown_text": markdown_text,
                "strategy_category": strategy_category, "strategy_code": strategy_code,
                "is_scaffolded": False, "lang": lang, "selected_paragraphs": selected_paragraphs,
                "cloze_density": cloze_density,
            })
        if only_edition != "standard":
            comp_md_scaf, scaf_keys = handler({
                "section_meta": section_meta, "kb": kb, "markdown_text": markdown_text,
                "strategy_category": strategy_category, "strategy_code": strategy_code,
                "is_scaffolded": True, "lang": lang, "selected_paragraphs": selected_paragraphs,
                "cloze_density": cloze_density,
            })
            if not keys:
                keys = scaf_keys
    else:
        comp_md_std, keys = render_central_idea_and_anti_copycat_component(
            section_meta, kb, "ci_01_subheading_gist", "pmi_none", False, lang=lang
        )
        comp_md_scaf, _ = render_central_idea_and_anti_copycat_component(
            section_meta, kb, "ci_01_subheading_gist", "pmi_none", True, lang=lang
        )

    fitted_std = ""
    if only_edition != "scaffolded":
        if is_es:
            std_blocks = [f"## Sección {sec_code}: {sec_title} (págs. {pp})", f"> **Enfoque de la estrategia:** {localized_strat_focus}", "", comp_md_std, "", f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
        else:
            std_blocks = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp})", f"> **Strategy Focus:** {clean_strat_focus}", "", comp_md_std, "", f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
        fitted_std, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in std_blocks if b.strip())), target_pages=1)

    fitted_scaf = ""
    if only_edition != "standard":
        if is_es:
            scaf_blocks = [f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)*", f"> **Enfoque de la estrategia:** {localized_strat_focus}", "", comp_md_scaf, "", f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
        else:
            scaf_blocks = [f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)*", f"> **Strategy Focus:** {clean_strat_focus}", "", comp_md_scaf, "", f"[GRADE_BOX: Sec {sec_code}   _____/100]"]
        fitted_scaf, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(b for b in scaf_blocks if b.strip())), target_pages=1)

    if only_edition == "scaffolded":
        fitted_std = fitted_scaf
    elif only_edition == "standard":
        fitted_scaf = fitted_std

    if is_es:
        exemplar_blocks = [
            f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {localized_strat_name}",
            f"**Referencia del libro:** págs. {pp}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100",
            "", "### Respuesta modelo auténtica de estudiante de 8.º grado",
            f"> *Muestra de respuesta del estudiante para la Sección {sec_code}:*", "",
        ]
    else:
        exemplar_blocks = [
            f"# Student Exemplar & Answer Key: Sec. {sec_code} — {strategy_name}",
            f"**Textbook Reference:** pp. {pp}  |  **Target Standard:** {std_code}  |  **Score:** 100/100",
            "", "### Authentic 8th-Grade Student Model Response",
            f"> *Student Response Sample for Section {sec_code}:*", "",
        ]
    for k_item in keys:
        exemplar_blocks.append(f"- **{k_item}**")
    if kb.get("printed_main_idea"):
        ground_lbl = f"*Fundamentación en el libro de texto (pág. {section_meta.get('start_page', '')}):*" if is_es else f"*Textbook Source Grounding (p. {section_meta.get('start_page', '')}):*"
        exemplar_blocks.append(f"\n{ground_lbl} \"{kb['printed_main_idea']}\"")

    return {
        "student_standard_md": fitted_std,
        "student_scaffolded_md": fitted_scaf,
        "exemplar_md": sanitize_export_text("\n\n".join(exemplar_blocks)),
        "strategy_name": localized_strat_name,
        "standard_code": std_code,
        "section_code": sec_code,
        "section_title": sec_title,
        "printed_pages": pp,
        "chapter_num": ch_num,
        "keys": keys,
        "lang": lang,
    }


def build_multi_section_strategy_handout(
    section_metas: List[Dict[str, Any]],
    strategy_code: str = "ro_02_multi_section_cause_effect",
    is_scaffolded: bool = False,
    lang: str = "en",
) -> Dict[str, Any]:
    """Builds a standalone multi-section Cause & Effect synthesis worksheet spanning 2 to 3 sections."""
    is_es = (lang == "es")
    localized_metas = [
        get_localized_section_meta(sm, lang="es") if is_es else sm
        for sm in section_metas[:3]
    ]

    rows_data: List[Dict[str, str]] = []
    for sm in localized_metas:
        sec_code = str(sm["section_code"])
        md_txt = read_markdown_cached(sm.get("md_file", ""))
        kb = build_dynamic_section_knowledge(sm, md_txt, lang=lang)
        clean_subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]
        for sh in clean_subs:
            rows_data.append({
                "sec_code": sec_code,
                "sh_name": sh["name"],
                "cause": sh["cause"],
                "effect": sh["effect"],
                "citation": sh.get("citation", f"[Sec {sec_code}, ¶1–2]"),
            })

    first_sec, last_sec = localized_metas[0], localized_metas[-1]
    sec_range = f"{first_sec['section_code']}–{last_sec['section_code']}"
    pp_range = f"{first_sec['start_page']}–{last_sec['end_page']}"
    ch_num = first_sec["chapter_num"]
    ch_title = first_sec.get("chapter_title", "")
    std_code = "CCSS RH.6-8.5"

    if is_es:
        strat_name = "Síntesis de causa y efecto multisección"
        hdr_std = f"## Secciones {sec_range}: {ch_title} (págs. {pp_range})"
        hdr_scaf = f"## Secciones {sec_range}: {ch_title} (págs. {pp_range}) *(Edición con apoyo didáctico)*"
        dir_str = f"**Instrucciones:** Examina cómo los acontecimientos de las Secciones {sec_range} (págs. {pp_range}) se conectan en una cadena de causa y efecto."
        tbl_hdr = "| Sección y subtítulo | Causa histórica (¿Qué ocurrió primero?) | Efecto histórico (¿Qué ocurrió como resultado?) |"
        eff_lbl, bec_lbl, res_lbl = "Efecto", "Porque", "Como resultado,"
    else:
        strat_name = "Multi-Section Cause & Effect Synthesis"
        hdr_std = f"## Sections {sec_range}: {ch_title} (Textbook pp. {pp_range})"
        hdr_scaf = f"## Sections {sec_range}: {ch_title} (Textbook pp. {pp_range}) *(Scaffolded Support)*"
        dir_str = f"**Directions:** Trace how events across Sections {sec_range} (pp. {pp_range}) form a historical Cause & Effect chain. Complete each missing cause or effect using text evidence."
        tbl_hdr = "| Section & Subheading | Historical Cause (What Happened First?) | Historical Effect (What Happened as a Result?) |"
        eff_lbl, bec_lbl, res_lbl = "Effect", "Because", "As a result,"

    def _build_table(is_scaf_tbl: bool) -> Tuple[str, List[str]]:
        t_lines = [dir_str, "", tbl_hdr, "| :--- | :--- | :--- |"]
        t_keys: List[str] = []
        for idx, r in enumerate(rows_data, start=1):
            loc_cell = f"**Sec. {r['sec_code']}**<br>{r['sh_name']}"
            if idx % 2 == 1:
                c_cell = _table_cell_safe(r["cause"])
                e_cell = f"**{eff_lbl} {idx}:** *{res_lbl}* _______________________________________<br>___________________________________________" if is_scaf_tbl else "___________________________________________<br>___________________________________________"
                t_keys.append(f"Row {idx} Effect (Sec {r['sec_code']} • {r['sh_name']}): {r['effect']} {r['citation']}")
            else:
                c_cell = f"*{bec_lbl}* _______________________________________<br>___________________________________________" if is_scaf_tbl else "___________________________________________<br>___________________________________________"
                e_cell = _table_cell_safe(r["effect"])
                t_keys.append(f"Row {idx} Cause (Sec {r['sec_code']} • {r['sh_name']}): {r['cause']} {r['citation']}")
            t_lines.append(f"| {loc_cell} | {c_cell} | {e_cell} |")
        return "\n".join(t_lines), t_keys

    tbl_std, keys = _build_table(is_scaf_tbl=False)
    tbl_scaf, _ = _build_table(is_scaf_tbl=True)

    std_md = sanitize_export_text(f"{hdr_std}\n\n> **{t('strategy_focus_prefix', lang=lang)}** {strat_name}\n\n{tbl_std}\n\n[GRADE_BOX: Secs. {sec_range}   _____/100]")
    scaf_md = sanitize_export_text(f"{hdr_scaf}\n\n> **{t('strategy_focus_prefix', lang=lang)}** {strat_name}\n\n{tbl_scaf}\n\n[GRADE_BOX: Secs. {sec_range}   _____/100]")
    fitted_std, _ = enforce_page_budget_guardrail(std_md, target_pages=1)
    fitted_scaf, _ = enforce_page_budget_guardrail(scaf_md, target_pages=1)

    if is_es:
        ex_blocks = [
            f"# Modelo y clave de respuestas para el docente: Secciones {sec_range} — {strat_name}",
            f"**Referencia del libro:** págs. {pp_range}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100",
            "", "### Respuesta modelo auténtica de estudiante de 8.º grado",
            f"> *Muestra de respuesta del estudiante para las Secciones {sec_range}:*", "",
        ]
    else:
        ex_blocks = [
            f"# Student Exemplar & Answer Key: Sec. {sec_range} — {strat_name}",
            f"**Textbook Reference:** pp. {pp_range}  |  **Target Standard:** {std_code}  |  **Score:** 100/100",
            "", "### Authentic 8th-Grade Student Model Response",
            f"> *Student Response Sample for Sections {sec_range}:*", "",
        ]
    for k_item in keys:
        ex_blocks.append(f"- **{k_item}**")

    return {
        "student_standard_md": fitted_std,
        "student_scaffolded_md": fitted_scaf,
        "exemplar_md": sanitize_export_text("\n\n".join(ex_blocks)),
        "strategy_name": strat_name,
        "standard_code": std_code,
        "section_code": sec_range,
        "section_title": f"{ch_title} (Secs. {sec_range})",
        "printed_pages": pp_range,
        "chapter_num": ch_num,
        "keys": keys,
        "lang": lang,
    }


def build_custom_modular_packet(
    pages_config: List[Dict[str, Any]],
    include_cover: bool = False,
    cover_mode: str = "central_idea_tracker",
    footer_mode: str = "gb_01_points_stamp",
    packet_title: Optional[str] = None,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Assembles a custom modular student packet and matching teacher answer key page-by-page.
    Decoupled from Chromium PDF compilation so previews render instantaneously.
    """
    all_blocks_flat = [blk for p in (pages_config or []) for blk in get_page_blocks(p)]

    if not pages_config or not all_blocks_flat:
        empty_md = "## Empty Packet\n\nNo pages currently in packet. Add a page to begin."
        empty_html = format_booklet_for_web(empty_md)
        return {
            "student_packet_md": empty_md,
            "student_packet_html": empty_html,
            "teacher_key_md": empty_md,
            "teacher_key_html": empty_html,
            "student_pages_md": [],
            "teacher_pages_md": [],
            "page_summaries": [],
            "has_cover": False,
            "student_pdf_bytes": b"",
            "teacher_pdf_bytes": b"",
            "bundle_zip_bytes": b"",
            "total_pages": 0,
            "base_filename": "Empty_Packet",
            "is_single_section": True,
            "primary_chapter_num": 1,
            "primary_chapter_title": "Curriculum",
            "primary_section_code": "1.1",
            "primary_section_title": "Section",
            "lang": lang,
        }

    first_sec = all_blocks_flat[0]["section_meta"]
    if lang == "es":
        first_sec = get_localized_section_meta(first_sec, lang="es")

    ch_num = first_sec.get("chapter_num", 1)
    ch_title = first_sec.get("chapter_title", f"Chapter {ch_num}")
    sec_code = str(first_sec.get("section_code", "1.1"))
    sec_title = first_sec.get("title", "Section")

    all_ch_nums = sorted({b["section_meta"].get("chapter_num", ch_num) for b in all_blocks_flat})
    all_sec_codes = [str(b["section_meta"].get("section_code", "")) for b in all_blocks_flat]
    is_single_sec = len(all_ch_nums) == 1 and len(set(all_sec_codes)) == 1

    lang_suffix = "_ES" if lang == "es" else ""
    if is_single_sec:
        base_filename = f"Chp{ch_num:02d}_Sec{sec_code}_Packet{lang_suffix}"
    elif len(all_ch_nums) == 1:
        clean_sec_range = f"{all_sec_codes[0]}-{all_sec_codes[-1]}" if all_sec_codes else f"Sec{sec_code}"
        base_filename = f"Chp{ch_num:02d}_Sec{clean_sec_range}_Packet{lang_suffix}"
    else:
        base_filename = f"Custom_Chp{all_ch_nums[0]}-Chp{all_ch_nums[-1]}_Packet{lang_suffix}"

    student_pages_md: List[str] = []
    teacher_pages_md: List[str] = []
    page_summaries: List[Dict[str, Any]] = []

    has_cover = bool(include_cover and len(pages_config) >= 2 and cover_mode != "none")
    if has_cover:
        cov_md = render_front_cover_page(ch_num, ch_title, pages_config, cover_mode, lang=lang)
        if cov_md:
            student_pages_md.append(cov_md)
            teacher_pages_md.append(cov_md)
            page_summaries.append({
                "title": "Cover Page",
                "subtitle": "Packet Cover",
                "is_cover": True,
                "is_scaffolded": False,
                "sec_codes": [],
            })

    for idx, p_cfg in enumerate(pages_config, 1):
        res = build_packed_page_content(page_cfg=p_cfg, footer_mode=footer_mode, lang=lang)
        p_blocks = get_page_blocks(p_cfg)
        side = p_cfg.get("spread_side", "")
        side_tag = " (Left)" if (p_cfg.get("page_mode") == "packed" and side == "left") else (" (Right)" if (p_cfg.get("page_mode") == "packed" and side == "right") else "")
        student_pages_md.append(res["student_md"])
        teacher_pages_md.append(res["teacher_md"])
        page_summaries.append({
            "title": f"Page {idx}: {res['page_title']}{side_tag}",
            "subtitle": res["page_subtitle"],
            "is_cover": False,
            "is_scaffolded": any(bool(b.get("is_scaffolded", False)) for b in p_blocks),
            "sec_codes": res["sec_codes"],
        })

    full_student_md = "\n\n[PAGE_BREAK]\n\n".join(student_pages_md)
    full_teacher_md = "\n\n[PAGE_BREAK]\n\n".join(teacher_pages_md)

    return {
        "student_packet_md": full_student_md,
        "student_packet_html": format_booklet_for_web(full_student_md),
        "teacher_key_md": full_teacher_md,
        "teacher_key_html": format_booklet_for_web(full_teacher_md),
        "student_pages_md": student_pages_md,
        "teacher_pages_md": teacher_pages_md,
        "page_summaries": page_summaries,
        "has_cover": has_cover,
        "student_pdf_bytes": b"",
        "teacher_pdf_bytes": b"",
        "bundle_zip_bytes": b"",
        "total_pages": len(student_pages_md),
        "base_filename": base_filename,
        "is_single_section": is_single_sec,
        "primary_chapter_num": ch_num,
        "primary_chapter_title": ch_title,
        "primary_section_code": sec_code,
        "primary_section_title": sec_title,
        "lang": lang,
    }


def generate_section_packet(
    section_meta: Dict[str, Any],
    markdown_text: str = "",
    blueprint: Optional[Dict[str, Any]] = None,
    is_scaffolded: bool = False,
    lang: str = "en",
) -> Dict[str, Any]:
    """Generates a section packet with clipboard entry for legacy/script callers."""
    bp = blueprint or {}
    if lang == "es":
        section_meta = get_localized_section_meta(section_meta, lang="es")
    if not markdown_text and section_meta.get("md_file"):
        markdown_text = read_markdown_cached(section_meta["md_file"])

    kb = build_dynamic_section_knowledge(section_meta, markdown_text, lang=lang)
    ci_code = bp.get("central_idea_strategy", "ci_01_subheading_gist")
    pmi_code = bp.get("printed_main_idea_mode", "pmi_01_prove_it")
    read_code = bp.get("reading_organizer", "read_02_say_something")
    vocab_mode = bp.get("vocab_mode", "vocab_compact_box")
    reading_mode = bp.get("reading_mode", "mode_01_partner_chunk")
    pages_per_sec = int(bp.get("pages_per_section", 1))
    grade_mode = bp.get("grade_box_mode", "points_100")

    sec_code = str(section_meta["section_code"])
    pp = section_meta["printed_pages"]

    vocab_md, vocab_keys = render_vocab_component(section_meta, kb, vocab_mode, is_scaffolded, lang=lang)
    read_md, read_keys = render_reading_organizer_component(section_meta, kb, read_code, reading_mode, is_scaffolded, lang=lang)
    ci_md, ci_keys = render_central_idea_and_anti_copycat_component(section_meta, kb, ci_code, pmi_code, is_scaffolded, lang=lang)
    twr_md, twr_keys = render_builtin_questions_and_optional_twr(section_meta, kb, bp, {}, is_scaffolded, lang=lang)

    all_keys = vocab_keys + read_keys + ci_keys + twr_keys
    header = f"## Section {sec_code}: {section_meta['title']} (pp. {pp})"
    footer_tok = format_packet_footer_token(grade_mode, f"Sec {sec_code}", lang=lang)

    if pages_per_sec <= 1:
        parts = [header, vocab_md, read_md, ci_md, twr_md, footer_tok]
        student_md, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(p for p in parts if p.strip())), target_pages=1)
    else:
        p1, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(p for p in [header, vocab_md, read_md] if p.strip())), target_pages=1)
        p2, _ = enforce_page_budget_guardrail(sanitize_export_text("\n\n".join(p for p in [f"{header} — Part 2", ci_md, twr_md, footer_tok] if p.strip())), target_pages=1)
        student_md = f"{p1}\n\n[PAGE_BREAK]\n\n{p2}"

    teacher_md = sanitize_export_text(
        f"# Teacher Answer Key: Sec. {sec_code} — {section_meta['title']}\n\n"
        + "\n".join(f"- **{k}**" for k in all_keys)
    )
    return {
        "student_md": student_md,
        "teacher_md": teacher_md,
        "clipboard_entry": {
            "section_code": sec_code,
            "section_title": section_meta["title"],
            "printed_pages": pp,
            "printed_main_idea": kb.get("printed_main_idea", ""),
            "exemplar_central_idea": kb.get("exemplar_central_idea", ""),
            "vocab_words": [v.get("word", "") for v in section_meta.get("official_vocab", []) if v.get("word")],
            "keys": all_keys,
            "summary_preview": _clean_word_truncate(kb.get("exemplar_central_idea", ""), 80),
        },
        "table_cell_safe": _table_cell_safe(kb.get("printed_main_idea", "")),
    }
