"""The Writing Revolution (TWR) strategy renderers with genuine Standard vs. Scaffolded support."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from src.curriculum.loader import _clean_word_truncate, _normalize_inline_text, get_ch5_twr_stems
from src.curriculum.registry import register_strategy
from src.i18n import t
from src.rendering.guardrails import DOTTED_LINE, SOLID_LINE


def get_twr_because_but_so_stem(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
) -> str:
    """Returns a capitalized historical stem for TWR 'Because, But, So' without section-prefix leaks."""
    sec_code = str(section_meta.get("section_code", "")).strip()
    ch_num = section_meta.get("chapter_num", 0)
    ch5_stems = get_ch5_twr_stems(lang=lang)
    if ch_num == 5 and sec_code in ch5_stems:
        return ch5_stems[sec_code]

    fallback = (
        "Los acontecimientos históricos marcaron el desarrollo de este período"
        if lang == "es" else
        "Historical developments shaped the events of this period"
    )
    raw = _normalize_inline_text(
        kb.get("printed_main_idea")
        or section_meta.get("printed_main_idea")
        or (kb.get("subheadings", [{}])[0].get("gist") if kb.get("subheadings") else "")
        or fallback
    )

    if lang == "es":
        cleaned = re.sub(r"^(?:En\s+la\s+secci[óo]n|En\s+secci[óo]n)\s+[^\s,()]+(?:\s*\([^)]*\))?,?\s*", "", raw, flags=re.IGNORECASE)
    else:
        cleaned = re.sub(r"^In\s+Section\s+[^\s,()]+(?:\s*\([^)]*\))?,?\s*", "", raw, flags=re.IGNORECASE)

    sec_title = section_meta.get("title", "")
    if sec_title:
        cleaned = re.sub(r"\(" + re.escape(sec_title) + r"\),?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip().rstrip(".,;:")
    return (cleaned[0].upper() + cleaned[1:]) if cleaned else fallback


def get_twr_subordinating_clause(gist: str, max_words: int = 14, lang: str = "en") -> str:
    """Extracts a coherent dependent clause from a subheading gist without language leaks."""
    if not gist:
        return (
            "los acontecimientos históricos marcaron esta era"
            if lang == "es" else
            "historical events shaped this era"
        )

    text = _normalize_inline_text(re.sub(r"\[.*?\]", "", gist)).rstrip(".!?;:,")
    text = re.sub(
        r"^(?:even\s+though|although|though|while|when|because|since|after|before|"
        r"aunque|cuando|mientras|porque|despu[ée]s\s+de\s+que|antes\s+de\s+que|a\s+pesar\s+de\s+que)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()

    words = text.split()
    if len(words) <= max_words:
        clause = text
    else:
        comma_indices = [i for i, w in enumerate(words[: max_words + 4]) if w.endswith((",", ";"))]
        valid_commas = [i for i in comma_indices if i >= 4]
        if valid_commas:
            clause = " ".join(words[: valid_commas[-1] + 1]).rstrip(",;")
        else:
            clause = " ".join(words[:max_words])

    dangling_stops = {
        "of", "the", "a", "an", "to", "in", "on", "for", "with", "by", "from", "and", "or", "at", "into",
        "de", "del", "el", "la", "los", "las", "un", "una", "en", "a", "con", "por", "para", "y", "o", "al",
    }
    c_words = clause.split()
    while len(c_words) > 4 and c_words[-1].rstrip(",;:-–").lower() in dangling_stops:
        c_words.pop()
    clause = " ".join(c_words).strip().rstrip(",;:-–")

    if clause:
        first_w = clause.split()[0]
        proper_starters = {
            "king", "queen", "parliament", "congress", "britain", "great", "american", "america",
            "george", "thomas", "benjamin", "patrick", "john", "paul", "samuel", "france", "spain",
            "new", "massachusetts", "virginia", "boston", "philadelphia", "gran", "estados", "américa",
            "nueva", "francia", "españa", "washington", "lincoln", "jefferson", "jackson",
        }
        if first_w.lower() not in proper_starters:
            clause = clause[0].lower() + clause[1:]
    return clause


def render_twr_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    twr_code: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders any TWR strategy with genuine Standard vs. Scaffolded support and era-neutral fallbacks."""
    is_es = (lang == "es")
    pp = section_meta["printed_pages"]
    sec_title = section_meta.get("title", "")
    subs = kb.get("subheadings", [])
    blocks: List[str] = []
    keys: List[str] = []

    if not twr_code or twr_code == "twr_none":
        return "", []

    stem_base = get_twr_because_but_so_stem(section_meta, kb, lang=lang)

    if twr_code == "twr_because_but_so":
        ext_label = "Extensión de escritura (Porque, Pero, Por lo tanto):" if is_es else "Writing Extension (Because, But, So):"
        blocks.append(f"**{ext_label}** {t('twr_bbs_directions', lang=lang)}")
        if is_scaffolded and kb.get("word_bank"):
            blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")

        if is_scaffolded:
            c_hint = _clean_word_truncate(subs[0].get("cause", ""), 34) if subs else ""
            e_hint = _clean_word_truncate(subs[-1].get("effect", ""), 34) if subs else ""
            b_starter = (f"*{c_hint}* " if c_hint else "") + "____________________________________________________"
            but_starter = "*sin embargo / por otro lado,* " if is_es else "*however,* "
            so_starter = (f"*{e_hint}* " if e_hint else "") + "____________________________________________________"
            blocks.extend([
                f"1. {stem_base} **{t('twr_bbs_because', lang=lang)}** {b_starter}\n{SOLID_LINE}",
                f"2. {stem_base}, **{t('twr_bbs_but', lang=lang)}** {but_starter}____________________________________________________\n{SOLID_LINE}",
                f"3. {stem_base}, **{t('twr_bbs_so', lang=lang)}** {so_starter}\n{SOLID_LINE}",
            ])
        else:
            blocks.extend([
                f"1. {stem_base} **{t('twr_bbs_because', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
                f"2. {stem_base}, **{t('twr_bbs_but', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
                f"3. {stem_base}, **{t('twr_bbs_so', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
            ])
        keys.extend([
            f"TWR Because Stem: {stem_base} {t('twr_bbs_because', lang=lang)} ... (verify causal evidence from pp. {pp})",
            f"TWR But Stem: {stem_base}, {t('twr_bbs_but', lang=lang)} ... (verify contrasting evidence from pp. {pp})",
            f"TWR So Stem: {stem_base}, {t('twr_bbs_so', lang=lang)} ... (verify consequent evidence from pp. {pp})",
        ])

    elif twr_code == "twr_subordinating":
        ext_label = "Extensión de escritura (Conjunciones subordinantes):" if is_es else "Writing Extension (Subordinating Conjunctions):"
        c1_tag = "Aunque" if is_es else "Although"
        c2_tag = "Cuando" if is_es else "When"
        sh1_gist = subs[0]["gist"] if subs else ""
        sh2_gist = subs[-1]["gist"] if subs else ""
        stem1 = get_twr_subordinating_clause(sh1_gist, lang=lang)
        stem2 = get_twr_subordinating_clause(sh2_gist, lang=lang)
        blocks.append(f"**{ext_label}** {t('twr_subordinating_directions', lang=lang, pages=pp)}")
        if is_scaffolded and kb.get("word_bank"):
            blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")
        if is_scaffolded:
            e1 = _clean_word_truncate(subs[0].get("effect", ""), 32) if subs else ""
            e2 = _clean_word_truncate(subs[-1].get("effect", ""), 32) if subs else ""
            blocks.extend([
                f"1. **{c1_tag}** {stem1}, *{(e1 + ' ') if e1 else ''}*____________________________________________________\n{SOLID_LINE}",
                f"2. **{c2_tag}** {stem2}, *{(e2 + ' ') if e2 else ''}*____________________________________________________\n{SOLID_LINE}",
            ])
        else:
            blocks.extend([
                f"1. **{c1_tag}** {stem1},\n{SOLID_LINE}\n{SOLID_LINE}",
                f"2. **{c2_tag}** {stem2},\n{SOLID_LINE}\n{SOLID_LINE}",
            ])
        keys.append(f"Writing Extension (Subordinating Conjunctions): {kb['exemplar_central_idea']}")

    elif twr_code == "twr_kernel_expansion":
        # Derive era-neutral kernel sentence from the section's own subheading or title
        if subs:
            k_subj = _clean_word_truncate(subs[0].get("gist", ""), 52) + "."
        else:
            k_subj = f"Los acontecimientos en {sec_title} cambiaron este período." if is_es else f"Events in {sec_title} changed this period."
        ext_label = "Extensión de escritura (Expansión de oraciones):" if is_es else "Writing Extension (Sentence Expansion):"
        blocks.append(f"**{ext_label}** {t('twr_kernel_directions', lang=lang, pages=pp)}")
        if is_scaffolded and kb.get("word_bank"):
            blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:4])}**")
        blocks.extend([
            f"**{t('twr_kernel_label', lang=lang)}** *{k_subj}*",
            f"- **{'¿Cuándo?' if is_es else 'When?'}** {DOTTED_LINE}",
            f"- **{'¿Dónde?' if is_es else 'Where?'}** {DOTTED_LINE}",
            f"- **{'¿Por qué?' if is_es else 'Why?'}** {DOTTED_LINE}",
            f"**{t('twr_kernel_expanded_label', lang=lang)}**",
        ])
        if is_scaffolded:
            starter = "En " if is_es else "During "
            blocks.append(f"*{starter}*____________________________________________________\n{SOLID_LINE}")
        else:
            blocks.extend([SOLID_LINE, SOLID_LINE])
        keys.append(f"Writing Extension (Sentence Expansion): {kb['exemplar_central_idea']}")

    elif twr_code == "twr_appositives":
        v_words = [v.get("word") for v in section_meta.get("official_vocab", []) if v.get("word")]
        if not v_words:
            v_words = [w for w in kb.get("word_bank", []) if w]

        def _cap_first(s: str) -> str:
            s = s.strip()
            return (s[0].upper() + s[1:]) if s else s

        if is_es:
            app_subj1 = _cap_first(v_words[0]) if v_words else sec_title
            app_subj2 = _cap_first(v_words[1]) if len(v_words) > 1 else (subs[0]["name"].split("(")[0].strip().title() if subs else sec_title)
            blocks.append(f"**Extensión de escritura (Aposiciones):** {t('twr_appositives_directions', lang=lang)}")
            if is_scaffolded:
                blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb.get('word_bank', [])[:4])}**")
                blocks.extend([
                    f"1. **{app_subj1}**, *un concepto o hecho clave de las págs. {pp} que* _________________________, influyó en los acontecimientos de esta sección.",
                    f"2. **{app_subj2}**, *una parte importante de este período que* _________________________, ayudó a explicar los cambios descritos en la lectura.",
                ])
            else:
                blocks.extend([
                    f"1. **{app_subj1}**, ____________________________________________, influyó en los acontecimientos descritos en las págs. {pp}.",
                    f"2. **{app_subj2}**, ____________________________________________, marcó el desarrollo histórico de esta sección.",
                ])
        else:
            app_subj1 = _cap_first(v_words[0]) if v_words else sec_title
            app_subj2 = _cap_first(v_words[1]) if len(v_words) > 1 else (subs[0]["name"].split("(")[0].strip().title() if subs else sec_title)
            blocks.append(f"**Writing Extension (Appositive Phrases):** {t('twr_appositives_directions', lang=lang)}")
            if is_scaffolded:
                blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb.get('word_bank', [])[:4])}**")
                blocks.extend([
                    f"1. **{app_subj1}**, *a key development on pp. {pp} that* _________________________, shaped the events in this section.",
                    f"2. **{app_subj2}**, *an important part of this period that* _________________________, helps explain the outcomes described in the reading.",
                ])
            else:
                blocks.extend([
                    f"1. **{app_subj1}**, ____________________________________________, influenced the historical developments on pp. {pp}.",
                    f"2. **{app_subj2}**, ____________________________________________, played a key role in the events of this section.",
                ])
        keys.append(f"Writing Extension (Appositives): {kb['exemplar_central_idea']}")

    elif twr_code == "twr_spo":
        # Single-Paragraph Outline (Topic Sentence + 3-4 Note Lines + Concluding Sentence)
        if is_es:
            blocks.append(f"**Esquema de un solo párrafo (EOP):** Organiza un párrafo de idea central utilizando evidencia de las páginas {pp}.")
            if is_scaffolded and kb.get("word_bank"):
                blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")
            if is_scaffolded:
                blocks.append(f"- **O.T. (Oración temática):** *{kb.get('scaffolded_central_idea_stem', stem_base)}*")
            else:
                blocks.append(f"- **O.T. (Oración temática):**\n{SOLID_LINE}")
            for i in range(1, 4):
                blocks.append(f"- **Nota {i} (Evidencia):** {DOTTED_LINE}")
            blocks.append(f"- **O.C. (Oración concluyente):**\n{SOLID_LINE}")
        else:
            blocks.append(f"**Single-Paragraph Outline (SPO):** Plan a complete central-idea paragraph using evidence from pages {pp}.")
            if is_scaffolded and kb.get("word_bank"):
                blocks.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")
            if is_scaffolded:
                blocks.append(f"- **T.S. (Topic Sentence):** *{kb.get('scaffolded_central_idea_stem', stem_base)}*")
            else:
                blocks.append(f"- **T.S. (Topic Sentence):**\n{SOLID_LINE}")
            for i in range(1, 4):
                blocks.append(f"- **Detail {i} (Text Evidence):** {DOTTED_LINE}")
            blocks.append(f"- **C.S. (Concluding Sentence):**\n{SOLID_LINE}")
        keys.append(f"Single-Paragraph Outline (SPO) Exemplar: {kb['exemplar_central_idea']}")

    return "\n\n".join(blocks), keys


def render_builtin_questions_and_optional_twr(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    blueprint: Dict[str, Any],
    rec_info: Dict[str, Any],
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders toggled-on Textbook Historical Thinking / Critical Viewing questions and Optional TWR."""
    is_es = (lang == "es")
    ht = section_meta.get("historical_thinking", {})
    cv = section_meta.get("critical_viewing", [])
    blocks: List[str] = []
    keys: List[str] = []

    if blueprint.get("include_reading_check_q1") and ht.get("q1_reading_check"):
        q1 = ht["q1_reading_check"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        q1_title = f"**Verificación de lectura del libro ({pg_lbl}):** *{q1}*" if is_es else f"**Textbook Reading Check ({pg_lbl}):** *{q1}*"
        blocks.append(q1_title)
        if is_scaffolded:
            s_tag = "*Inicio de oración:" if is_es else "*Sentence Starter:"
            starter = _clean_word_truncate(kb["reading_check_a"], 42)
            blocks.append(f"{s_tag} {starter}* _________________________________________________________")
        else:
            blocks.append(SOLID_LINE)
        keys.append(f"Textbook #1 Reading Check ({pg_lbl}): {kb['reading_check_a']}")

    if blueprint.get("include_skill_q2") and ht.get("q2_skill"):
        q2 = ht["q2_skill"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        q2_title = f"**Habilidad de razonamiento histórico ({pg_lbl}):** *{q2}*" if is_es else f"**Historical Thinking Skill ({pg_lbl}):** *{q2}*"
        blocks.append(q2_title)
        blocks.append(SOLID_LINE)
        keys.append(f"Textbook #2 Skill Question ({pg_lbl}): {kb['skill_q2_a']}")

    if rec_info.get("include_critical_viewing") and cv:
        cv_title = f"**Observación crítica — Análisis de mapas y recursos visuales:** *{cv[0]}*" if is_es else f"**Critical Viewing — Map & Visual Analysis:** *{cv[0]}*"
        blocks.append(cv_title)
        blocks.append(SOLID_LINE)
        keys.append(f"Critical Viewing Analysis: {kb['critical_viewing_a']}")

    twr_code = blueprint.get("optional_twr_strategy", "twr_none")
    twr_md, twr_keys = render_twr_component(section_meta, kb, twr_code, is_scaffolded, lang=lang)
    if twr_md:
        blocks.append(twr_md)
        keys.extend(twr_keys)

    return "\n\n".join(blocks), keys


@register_strategy("twr_because_but_so", category="twr", standard="CCSS WHST.6-8.1", height_units=(9.6, 10.4))
@register_strategy("twr_subordinating", category="twr", standard="CCSS WHST.6-8.1", height_units=(8.2, 9.0))
@register_strategy("twr_kernel_expansion", category="twr", standard="CCSS WHST.6-8.2", height_units=(9.6, 10.2))
@register_strategy("twr_appositives", category="twr", standard="CCSS WHST.6-8.2", height_units=(8.0, 9.0))
@register_strategy("twr_spo", category="twr", standard="CCSS WHST.6-8.2", height_units=(9.8, 10.6))
def _handle_twr(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    return render_twr_component(
        ctx["section_meta"], ctx["kb"], ctx["strategy_code"], ctx["is_scaffolded"], lang=ctx["lang"]
    )
