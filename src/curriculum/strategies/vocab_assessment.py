"""Vocabulary, Section Assessment, and End-of-Chapter Review & Assessment renderers."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.curriculum.loader import _get_clean_vocab_definition
from src.curriculum.registry import register_strategy
from src.i18n import get_localized_essential_question, t
from src.rendering.guardrails import SOLID_LINE, sanitize_export_text
from src.strategy_bank import CHAPTER_STANDARDS_MAP


def render_vocab_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    vocab_mode: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders the teacher's chosen Vocabulary block (or empty if embedded only or zero vocab)."""
    if vocab_mode in ("vocab_embedded_only", "vocab_none"):
        return "", []

    is_es = (lang == "es")
    ht = section_meta.get("historical_thinking", {})
    if vocab_mode == "vocab_word_meaning_q3" and ht.get("q3_word_meaning"):
        q3_str = ht["q3_word_meaning"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        check_title = (
            f"**Comprobación de vocabulario en contexto ({pg_lbl}):** {q3_str}"
            if is_es else
            f"**Context Vocabulary Check ({pg_lbl}):** {q3_str}"
        )
        lines = [check_title]
        if is_scaffolded:
            starter = (
                "*Inicio de oración: Según el contexto de la oración, esta palabra significa* ____________________________________"
                if is_es else
                "*Sentence Starter: Based on the context of the sentence, this word means* ____________________________________"
            )
            lines.append(starter)
        else:
            lines.append(SOLID_LINE)
        k_lbl = f"Vocabulario en contexto (#3): {kb.get('word_meaning_q3_a', '')}" if is_es else f"Context Vocab (#3): {kb.get('word_meaning_q3_a', '')}"
        return "\n".join(lines), [k_lbl]

    vocab_items = section_meta.get("official_vocab", [])[:3]
    if not vocab_items:
        return "", []

    if is_es:
        p1_label = "**Parte 1: Vocabulario clave de la sección en contexto** — *Revisa cada definición del libro de texto y completa la comprobación rápida en la columna derecha.*"
        c1_head, c2_head, c3_head = "Término clave y pág.", "Definición oficial del libro de texto", "¿Cómo se conecta este término con esta sección? (Nota breve)"
    else:
        p1_label = "**Part 1: Key Section Vocabulary in Context** — *Review each textbook definition and complete the quick check in the right column.*"
        c1_head, c2_head, c3_head = "Key Term & Page", "Official Textbook Definition", "How does this term connect to this section? (Brief Note)"

    rows = [p1_label, f"| {c1_head} | {c2_head} | {c3_head} |", "| :--- | :--- | :--- |"]
    key_list: List[str] = []
    for v in vocab_items:
        w = v["word"]
        pg = v.get("page", section_meta["start_page"])
        pg_str = f"pág. {pg}" if is_es else f"p. {pg}"
        defn = _get_clean_vocab_definition(v, lang=lang)
        if is_scaffolded:
            prompt_cell = (
                f"*En esta sección, **{w}** es importante porque* ..............................."
                if is_es else
                f"*In this section, **{w}** is important because* ..............................."
            )
        else:
            prompt_cell = "..........................................................................................."
        rows.append(f"| **{w}** ({pg_str}) | {defn} | {prompt_cell} |")
        if is_es:
            key_list.append(f"**{w}** ({pg_str}): {defn} — Conectado directamente con los acontecimientos de la Sección {section_meta['section_code']}.")
        else:
            key_list.append(f"**{w}** ({pg_str}): {defn} — Connected directly to events in Section {section_meta['section_code']}.")

    return "\n".join(rows), key_list


@register_strategy("vocab_deep_dive", category="vocab_assessment", standard="CCSS RH.6-8.4", height_units=(9.5, 10.5))
def render_vocab_deep_dive(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    """
    Vocabulary Deep Dive renderer.
    Guards against empty official_vocab (62 EN / 47 ES sections) by falling back to kb['word_bank']
    so it NEVER emits a blank worksheet or orphaned colon (RULES.md §2.2).
    """
    section_meta = ctx["section_meta"]
    kb = ctx["kb"]
    is_scaffolded = ctx["is_scaffolded"]
    lang = ctx["lang"]
    is_es = (lang == "es")
    pp = section_meta["printed_pages"]

    vocab_items = list(section_meta.get("official_vocab", [])[:4])
    if not vocab_items:
        wb_terms = [w for w in kb.get("word_bank", [])[:4] if w]
        if not wb_terms:
            wb_terms = [section_meta.get("title", "Historical Concept")]
        subs = kb.get("subheadings", [])
        vocab_items = [
            {
                "word": term,
                "page": section_meta.get("start_page", ""),
                "definition": (
                    subs[idx % len(subs)]["gist"]
                    if subs else kb.get("printed_main_idea", "")
                ),
            }
            for idx, term in enumerate(wb_terms)
        ]

    lines: List[str] = []
    keys: List[str] = []

    if is_es:
        lines.append("**Instrucciones:** Usa la lectura del libro de texto para identificar el término histórico correcto que corresponde a cada definición.")
    else:
        lines.append("**Directions:** Use the textbook reading to identify the correct historical term matching each definition.")

    if is_scaffolded:
        wb_words = [v["word"] for v in vocab_items]
        lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(wb_words)}**")

    for i, v in enumerate(vocab_items, 1):
        defn = _get_clean_vocab_definition(v, lang=lang)
        lines.append(f"{i}. _________________________ : {defn}")
        keys.append(f"Vocab {i}: {v['word']} — {defn}")

    if is_es:
        lines.append(f"\n**Aplicación en contexto:** Escribe 1 oración completa usando un término del vocabulario para explicar un acontecimiento de las páginas {pp}:")
    else:
        lines.append(f"\n**Application in Context:** Write 1 complete sentence using a vocabulary term above to explain an event on pages {pp}:")
    lines.append(SOLID_LINE)
    lines.append(SOLID_LINE)
    keys.append(f"Application Exemplar: {kb.get('exemplar_central_idea', '')}")
    return "\n".join(lines), keys


@register_strategy("section_assessment", category="vocab_assessment", standard="CCSS RH.6-8.1", height_units=(9.5, 10.5))
def render_section_assessment(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    """
    Section Check & Quiz renderer.
    Reads say_something_q from kb['subheadings'][0] (not missing top-level kb) and uses era-neutral Q2.
    """
    section_meta = ctx["section_meta"]
    kb = ctx["kb"]
    is_scaffolded = ctx["is_scaffolded"]
    lang = ctx["lang"]
    is_es = (lang == "es")
    pp = section_meta["printed_pages"]
    sec_title = section_meta.get("title", "")
    subs = kb.get("subheadings", [])

    q1_prompt = (
        subs[0].get("say_something_q")
        if subs and subs[0].get("say_something_q")
        else (
            f"¿Cuál fue el acontecimiento principal explicado en las páginas {pp}?"
            if is_es else
            f"What was the main historical development explained on pages {pp}?"
        )
    )
    if len(subs) > 1 and subs[-1].get("say_something_q"):
        q2_prompt = subs[-1]["say_something_q"]
    elif is_es:
        q2_prompt = f"¿Por qué fueron importantes los acontecimientos de '{sec_title}' durante este período?"
    else:
        q2_prompt = f"Why were the developments in '{sec_title}' significant during this era?"

    lines: List[str] = []
    keys: List[str] = []

    if is_es:
        lines.append(f"**Instrucciones:** Responde cada pregunta con evidencia específica de las páginas {pp}.")
        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")
        lines.append(f"1. **Comprensión:** {q1_prompt}")
        if is_scaffolded:
            lines.append("*Inicio de oración: Según la lectura,* _________________________________________________________")
        else:
            lines.extend([SOLID_LINE, SOLID_LINE])
        lines.append(f"2. **Análisis histórico:** {q2_prompt}")
        if is_scaffolded:
            lines.append("*Inicio de oración: Estos acontecimientos fueron importantes porque* _________________________________________________________")
        else:
            lines.extend([SOLID_LINE, SOLID_LINE])
    else:
        lines.append(f"**Directions:** Answer each question using specific evidence from pages {pp}.")
        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'][:5])}**")
        lines.append(f"1. **Comprehension:** {q1_prompt}")
        if is_scaffolded:
            lines.append("*Sentence Starter: According to the reading,* _________________________________________________________")
        else:
            lines.extend([SOLID_LINE, SOLID_LINE])
        lines.append(f"2. **Historical Analysis:** {q2_prompt}")
        if is_scaffolded:
            lines.append("*Sentence Starter: These developments were significant because* _________________________________________________________")
        else:
            lines.extend([SOLID_LINE, SOLID_LINE])

    keys.append(f"Q1 Key: {subs[0]['gist'] if subs else kb.get('printed_main_idea', '')}")
    keys.append(f"Q2 Key: {kb.get('exemplar_central_idea', '')}")
    return "\n".join(lines), keys


def build_chapter_review_and_assessment(
    chapter_num: int,
    chapter_title: str,
    section_packets: List[Dict[str, Any]],
    chapter_review_data: Optional[Dict[str, Any]] = None,
    lang: str = "en",
) -> Dict[str, str]:
    """
    Generates an End-of-Chapter Central Idea Review & Assessment in EN or ES
    using dynamic chapter vocabulary & era-neutral CER stems (zero Ch5 leakage or raw HTML).
    """
    is_es = (lang == "es")
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP["5"])
    eq = get_localized_essential_question(chapter_num, ch_std.get("essential_question", ""), lang=lang)

    all_vocab: List[str] = []
    seen_v = set()
    for pkt in section_packets:
        for w in pkt["clipboard_entry"]["vocab_words"]:
            if w.lower() not in seen_v:
                all_vocab.append(w)
                seen_v.add(w.lower())

    def _build_test_md(is_scaf: bool) -> str:
        badge = (" *(Edición con apoyo didáctico)*" if is_es else " *(Scaffolded Edition)*") if is_scaf else ""
        if is_es:
            t_lines = [
                f"# Capítulo {chapter_num}: {chapter_title} — Repaso de idea central y evaluación{badge}",
                f"**Pregunta esencial del capítulo:** *{eq}*",
                "",
                "### Parte 1: Vocabulario histórico clave en contexto",
                "**Instrucciones:** Explica la importancia de un término histórico clave de cada sección estudiada.",
            ]
            if is_scaf and all_vocab:
                t_lines.append(f"**Banco de palabras:** *{', '.join(all_vocab[:8])}*")
            t_lines.append("")
            for idx, pkt in enumerate(section_packets[:5], start=1):
                ce = pkt["clipboard_entry"]
                t_lines.append(
                    f"{idx}. En *{ce['section_title']}* (págs. {ce['printed_pages']}), el término **_________________________** fue importante porque:"
                )
                if is_scaf:
                    t_lines.append(f"*Pista: Piensa en {ce['printed_main_idea'][:55]}...*")
                t_lines.append(SOLID_LINE)
            t_lines.extend([
                "",
                "### Parte 2: Ideas centrales de las secciones y evidencia de apoyo",
                "**Instrucciones:** Para cada sección estudiada en nuestro paquete, escribe la **Idea central** y cita 1 detalle histórico de apoyo.",
                "| Sección estudiada | Idea central y detalle histórico de apoyo |",
                "| :--- | :--- |",
            ])
            for pkt in section_packets[:6]:
                ce = pkt["clipboard_entry"]
                if is_scaf:
                    cell_p = f"**Idea central:** *{ce['exemplar_central_idea'][:42]}...*<br>**Detalle histórico:** ____________________________________"
                else:
                    cell_p = "**1. Idea central:** ____________________________________<br>**2. Detalle histórico:** ____________________________________"
                t_lines.append(f"| **Sec. {ce['section_code']}:** {ce['section_title']} *(págs. {ce['printed_pages']})* | {cell_p} |")
            t_lines.extend([
                "",
                "### Parte 3: Pregunta esencial y síntesis histórica",
                f"**Pregunta de síntesis:** *{eq}* Responde en un párrafo **AER (Afirmación–Evidencia–Razonamiento)** conectando al menos **dos secciones** del Capítulo {chapter_num}.",
            ])
            if is_scaf:
                t_lines.extend([
                    "- **AFIRMACIÓN (Responde la pregunta esencial):** *Los acontecimientos del Capítulo " + str(chapter_num) + " transformaron este período porque* _________________________________________________________",
                    "- **EVIDENCIA (Cita 2 hechos específicos de nuestro paquete):** *Primero, en la Sec. ____, _________________________. Segundo, en la Sec. ____, _________________________.*",
                    "- **RAZONAMIENTO (Explica su importancia histórica):** *Estos hechos demuestran que* _________________________________________________________",
                ])
            else:
                t_lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE, SOLID_LINE])
            return sanitize_export_text("\n".join(t_lines))

        t_lines = [
            f"# Chapter {chapter_num}: {chapter_title} — Central Idea Review & Assessment{badge}",
            f"**Chapter Essential Question:** *{eq}*",
            "",
            "### Part 1: Key Historical Vocabulary in Context",
            "**Directions:** Identify and explain a key vocabulary term from each studied section.",
        ]
        if is_scaf and all_vocab:
            t_lines.append(f"**Word Bank:** *{', '.join(all_vocab[:8])}*")
        t_lines.append("")

        for idx, pkt in enumerate(section_packets[:5], start=1):
            ce = pkt["clipboard_entry"]
            t_lines.append(
                f"{idx}. In *{ce['section_title']}* (pp. {ce['printed_pages']}), the term **_________________________** was important because:"
            )
            if is_scaf:
                t_lines.append(f"*Hint: Think about {ce['printed_main_idea'][:55]}...*")
            t_lines.append(SOLID_LINE)

        t_lines.extend([
            "",
            "### Part 2: Section Central Ideas & Supporting Evidence",
            "**Directions:** For each section studied in our packet, state the **Central Idea** and cite 1 supporting historical detail.",
            "| Section Studied | Central Idea & Supporting Historical Detail |",
            "| :--- | :--- |",
        ])
        for pkt in section_packets[:6]:
            ce = pkt["clipboard_entry"]
            if is_scaf:
                cell_p = f"**Central Idea:** *{ce['exemplar_central_idea'][:42]}...*<br>**Supporting Historical Detail:** ____________________________________"
            else:
                cell_p = "**1. Central Idea:** ____________________________________<br>**2. Supporting Historical Detail:** ____________________________________"
            t_lines.append(f"| **Sec. {ce['section_code']}:** {ce['section_title']} *(pp. {ce['printed_pages']})* | {cell_p} |")

        t_lines.extend([
            "",
            "### Part 3: Chapter Essential Question & Historical Thinking Synthesis",
            f"**Synthesis Prompt:** *{eq}* Answer in a 3-sentence **Claim–Evidence–Reasoning (CER)** paragraph connecting at least **two sections** from your Chapter {chapter_num} packet.",
        ])
        if is_scaf:
            t_lines.extend([
                f"- **CLAIM (Answer the Essential Question):** *The developments in Chapter {chapter_num} shaped this era because* _________________________________________________________",
                "- **EVIDENCE (Cite 2 specific events or developments from our packet):** *First, in Section ____, _________________________. Second, in Section ____, _________________________.*",
                "- **REASONING (Explain why this mattered historically):** *Together, these events show that* _________________________________________________________",
            ])
        else:
            t_lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE, SOLID_LINE])

        return sanitize_export_text("\n".join(t_lines))

    key_lines = [
        f"# Teacher Answer Key: Chapter {chapter_num} Central Idea Review & Assessment",
        f"**Essential Question:** *{eq}*",
        "",
        "### Part 1 & Part 2 Answer Key (By Active Section)",
    ]
    for pkt in section_packets:
        ce = pkt["clipboard_entry"]
        key_lines.append(
            f"- **Sec. {ce['section_code']} ({ce['section_title']}, pp. {ce['printed_pages']}):** "
            f"Vocab: *{', '.join(ce['vocab_words'])}* | **Central Idea:** {ce['exemplar_central_idea']}"
        )

    if chapter_review_data and chapter_review_data.get("questions"):
        key_lines.extend([
            "",
            f"### Official Textbook Chapter {chapter_num} Review Questions (pp. {chapter_review_data.get('printed_pages', '')})",
        ])
        for q in chapter_review_data["questions"][:10]:
            key_lines.append(f"- **Q{q['num']}:** {q['question']}")

    return {
        "standard_test_md": _build_test_md(is_scaf=False),
        "scaffolded_test_md": _build_test_md(is_scaf=True),
        "teacher_key_md": sanitize_export_text("\n".join(key_lines)),
    }
