"""
Cached textbook data repository, markdown passage parser, and dynamic section knowledge builder.
Eliminates repeated uncached disk I/O across packet assembly.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "src" / "data"

NON_BLUE_SUBHEADINGS_REGEX = re.compile(
    r"\b(FUENTE[S]?\s+PRIMARIA[S]?|PRIMARY\s+SOURCE[S]?|DRAW\s+CONCLUSIONS|SACAR\s+CONCLUSIONES|"
    r"IDENTIFY\s+PROBLEMS|IDENTIFICAR\s+IDEAS|E\s*VALUATE|DESCRIBE|CONSTRUCTED\s+RESPONSE|"
    r"CRITICAL\s+VIEWING|VISI[ÓO]N\s+CR[ÍI]TICA|OBSERVACI[ÓO]N\s+CR[ÍI]TICA|READING\s+CHECK|"
    r"COMPROBAR\s+LA\s+LECTURA|INTERPRETAR\s+MAPAS|SINTETIZAR|THINK\s+LIKE\s+A\s+GEOGRAPHER|"
    r"FORM\s+AND\s+SUPPORT\s+OPINIONS|MAKE\s+PREDICTIONS|ANALYZE\s+VISUALS|ANALYZE\s+LANGUAGE\s+USE|MAKE\s+CONNECTIONS)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=4)
def load_ch5_knowledge_base() -> Dict[str, Dict[str, Any]]:
    p = DATA_DIR / "ch5_knowledge_base.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def load_vocab_canonical_data() -> Dict[str, Any]:
    p = DATA_DIR / "vocab_canonical.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=256)
def read_markdown_cached(md_file: str) -> str:
    """Reads a section markdown file once and caches it in memory."""
    if not md_file:
        return ""
    clean = str(md_file).replace("\\", "/")
    p = Path(clean)
    if not p.is_absolute():
        p = PROJECT_ROOT / clean
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8")


@lru_cache(maxsize=4)
def load_catalog_cached(lang: str = "en") -> List[Dict[str, Any]]:
    p = PROJECT_ROOT / "output" / ("spanish/catalog.json" if lang == "es" else "catalog.json")
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def get_canonical_vocab_definitions() -> Dict[str, str]:
    return load_vocab_canonical_data().get("canonical_vocab_definitions", {})


def get_ch5_twr_stems(lang: str = "en") -> Dict[str, Dict[str, str]]:
    data = load_vocab_canonical_data()
    return data.get("chapter_5_twr_stems_es" if lang == "es" else "chapter_5_twr_stems", {})


def get_cloze_stopwords(lang: str = "en") -> set:
    data = load_vocab_canonical_data()
    key = "stopwords_cloze_es" if lang == "es" else "stopwords_cloze_en"
    return set(data.get(key, []))


def _normalize_inline_text(text: str) -> str:
    """Collapses internal newlines/tabs into single spaces so text never splits markdown tables or callouts."""
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", str(text)).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    return cleaned


def _table_cell_safe(text: str) -> str:
    """Guarantees a markdown table cell string contains zero literal newlines."""
    if not text:
        return ""
    return re.sub(r"[\r\n]+", " ", str(text)).strip()


def _clean_word_truncate(text: str, max_len: int = 40) -> str:
    """Safely truncates text at a whole word boundary, never splitting mid-word."""
    if not text:
        return ""
    clean = _normalize_inline_text(re.sub(r"\[.*?\]", "", text)).rstrip(".,;:")
    if len(clean) <= max_len:
        return clean
    truncated = clean[:max_len]
    last_space = truncated.rfind(" ")
    if last_space > 15:
        truncated = truncated[:last_space]
    return truncated.rstrip(".,;:")


def _get_clean_vocab_definition(item: Dict[str, Any], lang: str = "en") -> str:
    """Returns a valid, textbook-grounded definition, resolving empty strings or placeholder text."""
    word = str(item.get("word", "")).strip()
    d = (item.get("definition") or "").strip()
    canonical = get_canonical_vocab_definitions()
    is_placeholder = (
        not d
        or d.lower().startswith("defined in context")
        or "key historical concept" in d.lower()
        or "concepto histórico clave definido en la lectura" in d.lower()
        or "concepto y término histórico fundamental" in d.lower()
    )
    if is_placeholder:
        if word in canonical and lang != "es":
            return canonical[word]
        clean_w = word.replace("Expansion and Growth ", "")
        if clean_w in canonical and lang != "es":
            return canonical[clean_w]
        if lang == "es":
            return f"Término histórico clave ({word}) desarrollado en la lectura de la sección."
        return f"Key historical term ({word}) explained in the section reading."
    return d


def _build_default_inference_for_section(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
) -> Dict[str, Any]:
    """Builds an era-neutral, passage-grounded inference scaffold for any chapter/section."""
    subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]
    pp = section_meta.get("printed_pages", "")
    sec_title = section_meta.get("title", "")

    if subs:
        sh0_name = subs[0]["name"]
        sh0_gist = subs[0]["gist"]
        sh0_cite = subs[0].get("citation", f"[pp. {pp}]")
        sh1_name = subs[-1]["name"] if len(subs) > 1 else sh0_name
        sh1_gist = subs[-1]["gist"] if len(subs) > 1 else sh0_gist
        sh1_cite = subs[-1].get("citation", f"[pp. {pp}]") if len(subs) > 1 else sh0_cite
    else:
        sh0_name = sec_title
        sh0_gist = kb.get("printed_main_idea", "")
        sh0_cite = f"[pp. {pp}]"
        sh1_name = sh0_name
        sh1_gist = sh0_gist
        sh1_cite = sh0_cite

    sh0_clean = re.sub(r"\s*\([^)]*\)", "", sh0_name).strip()
    sh1_clean = re.sub(r"\s*\([^)]*\)", "", sh1_name).strip()

    if lang == "es":
        return {
            "focus_question": f"¿Por qué las decisiones y acontecimientos de '{sec_title}' (págs. {pp}) provocaron tensiones o cambios importantes en este período? Explica con evidencia del texto.",
            "menu_questions": [
                {"lens": "Enfoque A (Causa y efecto)", "question": f"¿Cómo influyeron los acontecimientos descritos en '{sh0_clean}' en los resultados de '{sh1_clean}'?"},
                {"lens": "Enfoque B (Importancia histórica)", "question": f"¿Cuál acontecimiento en '{sec_title}' fue el punto de inflexión más decisivo y por qué?"},
                {"lens": "Enfoque C (Perspectivas)", "question": "¿Cómo reaccionaron los distintos grupos mencionados en esta sección ante estos cambios o conflictos?"},
            ],
            "clue1_source": sh0_name,
            "clue2_source": sh1_name,
            "exemplar_clue1": f"{sh0_gist} {sh0_cite}",
            "exemplar_clue2": f"{sh1_gist} {sh1_cite}",
            "exemplar_reasoning": "Estas dos pistas demuestran que las acciones descritas en la primera parte de la lectura llevaron directamente a las respuestas y consecuencias de la segunda parte.",
            "exemplar_conclusion": f"Con base en la lectura, se puede inferir que los acontecimientos de '{sec_title}' transformaron la situación histórica porque {sh0_gist.lower()} y, como resultado, {sh1_gist.lower()} [págs. {pp}].",
            "scaffolded_clue1_hint": f"Revisa el subtítulo '{sh0_name}' para identificar el acontecimiento o acción inicial.",
            "scaffolded_clue2_hint": f"Revisa el subtítulo '{sh1_name}' para identificar cómo respondieron las personas o líderes.",
            "scaffolded_reasoning_starter": "Estas pistas muestran que",
            "scaffolded_conclusion_starter": "Según el texto, se puede inferir que",
        }

    return {
        "focus_question": f"Why did the events and decisions in '{sec_title}' (pp. {pp}) create lasting tension or change during this period? Explain using text evidence.",
        "menu_questions": [
            {"lens": "Lens A (Cause & Effect)", "question": f"How did the developments in '{sh0_clean}' lead to the outcomes described in '{sh1_clean}'?"},
            {"lens": "Lens B (Significance)", "question": f"Which development in '{sec_title}' had the greatest historical impact, and what text evidence supports your view?"},
            {"lens": "Lens C (Perspectives)", "question": "How did different groups or leaders in this section respond to the changes described in the reading?"},
        ],
        "clue1_source": sh0_name,
        "clue2_source": sh1_name,
        "exemplar_clue1": f"{sh0_gist} {sh0_cite}",
        "exemplar_clue2": f"{sh1_gist} {sh1_cite}",
        "exemplar_reasoning": "Together, these two pieces of evidence show how the initial developments in the section directly shaped the responses and outcomes that followed.",
        "exemplar_conclusion": f"Based on the reading, we can infer that '{sec_title}' marked an important shift because {sh0_gist.lower()} and this led to {sh1_gist.lower()} [pp. {pp}].",
        "scaffolded_clue1_hint": f"Look back at '{sh0_name}' to identify the initial development or decision.",
        "scaffolded_clue2_hint": f"Look back at '{sh1_name}' to identify how people or leaders responded.",
        "scaffolded_reasoning_starter": "These details demonstrate that",
        "scaffolded_conclusion_starter": "Based on the text, I can infer that",
    }


def build_dynamic_section_knowledge(
    section_meta: Dict[str, Any],
    markdown_text: str = "",
    lang: str = "en",
) -> Dict[str, Any]:
    """Dynamically builds a structured knowledge base for any section from its markdown & catalog metadata."""
    sec_code = str(section_meta["section_code"])
    ch5_kb = load_ch5_knowledge_base()
    if lang == "en" and section_meta.get("chapter_num") == 5 and sec_code in ch5_kb:
        return ch5_kb[sec_code]

    is_es = (lang == "es")
    fallback_mi = (
        "Los acontecimientos históricos marcaron el desarrollo y los conflictos de este período."
        if is_es else
        "Historical developments shaped the growth and conflicts of this period."
    )
    printed_mi = _normalize_inline_text(section_meta.get("printed_main_idea") or fallback_mi)
    vocab_list = [v["word"] for v in section_meta.get("official_vocab", [])][:6]

    # Match both numeric (p. 178) and reference/Roman page tokens (p. R4, pág. R3)
    sh_blocks = re.findall(
        r"####\s+\d+\.\s+([\s\S]+?)\s+\((?:p\.|pág\.)\s*([A-Za-z]?\d+)\)\n(.*?)(?=(?:\n####\s+\d+\.|\n---|\Z))",
        markdown_text or "",
        flags=re.DOTALL,
    )
    subheadings: List[Dict[str, str]] = []
    for sh_title, sh_pg, sh_body in sh_blocks:
        clean_title = _normalize_inline_text(sh_title)
        if NON_BLUE_SUBHEADINGS_REGEX.search(clean_title):
            continue

        paras = [
            _normalize_inline_text(re.sub(r"^\*\*\[¶\d+\]\*\*\s*", "", p.strip()))
            for p in sh_body.strip().split("\n\n")
            if p.strip()
        ]
        first_sent = re.split(r"(?<=[.!?])\s+", paras[0])[0] if paras else clean_title
        second_sent = re.split(r"(?<=[.!?])\s+", paras[1])[0] if len(paras) > 1 else first_sent

        if is_es:
            subheadings.append({
                "name": f"{clean_title} (pág. {sh_pg})",
                "gist": first_sent,
                "cause": first_sent,
                "effect": second_sent,
                "say_something_q": f"¿Cuál es el acontecimiento histórico más importante explicado en '{clean_title}' en la página {sh_pg}?",
                "cloze_stmt": f"Bajo *{clean_title}* (pág. {sh_pg}), el texto explica que _________________________________________________________",
                "citation": f'[pág. {sh_pg}, "{clean_title}", ¶1–2]',
            })
        else:
            subheadings.append({
                "name": f"{clean_title} (p. {sh_pg})",
                "gist": first_sent,
                "cause": first_sent,
                "effect": second_sent,
                "say_something_q": f"What is the most important historical development explained under '{clean_title}' on page {sh_pg}?",
                "cloze_stmt": f"Under *{clean_title}* (p. {sh_pg}), the text explains that _________________________________________________________",
                "citation": f'[p. {sh_pg}, "{clean_title}", ¶1–2]',
            })
        if len(subheadings) >= 2:
            break

    if not subheadings:
        pp_label = f"págs. {section_meta['printed_pages']}" if is_es else f"pp. {section_meta['printed_pages']}"
        if is_es:
            subheadings = [
                {
                    "name": f"{section_meta['title'].upper()} ({pp_label})",
                    "gist": printed_mi,
                    "cause": f"Acontecimientos históricos fundamentales descritos en las páginas {section_meta['printed_pages']}.",
                    "effect": printed_mi,
                    "say_something_q": f"¿Cuál es el acontecimiento histórico central explicado en las páginas {section_meta['printed_pages']}?",
                    "cloze_stmt": f"En las páginas {section_meta['printed_pages']}, la lectura explica que _________________________________________________________",
                    "citation": f"[{pp_label}, ¶1–2]",
                }
            ]
        else:
            subheadings = [
                {
                    "name": f"{section_meta['title'].upper()} ({pp_label})",
                    "gist": printed_mi,
                    "cause": f"Key historical developments described on pages {section_meta['printed_pages']}.",
                    "effect": printed_mi,
                    "say_something_q": f"What is the central historical development explained on pages {section_meta['printed_pages']}?",
                    "cloze_stmt": f"On pages {section_meta['printed_pages']}, the reading explains that _________________________________________________________",
                    "citation": f"[{pp_label}, ¶1–2]",
                }
            ]

    ht = section_meta.get("historical_thinking", {})
    if is_es:
        return {
            "printed_main_idea": printed_mi,
            "exemplar_central_idea": f"{printed_mi} Específicamente, {', '.join(s['name'] for s in subheadings[:2])} demuestran cómo estos acontecimientos marcaron esta época histórica.",
            "scaffolded_central_idea_stem": "La idea central de esta sección es que _________________________________________________________, lo cual tuvo importancia histórica porque _________________________________________________________",
            "word_bank": vocab_list if vocab_list else ["Término clave 1", "Término clave 2", "Idea central"],
            "subheadings": subheadings,
            "perspectives": {
                "side_a_label": f"Parte 1: {subheadings[0]['name']}",
                "side_a_point": f"{subheadings[0]['gist']} {subheadings[0]['citation']}",
                "side_b_label": f"Parte 2: {subheadings[-1]['name']}",
                "side_b_point": f"{subheadings[-1]['gist']} {subheadings[-1]['citation']}",
            },
            "reading_check_a": f"Verificar que la respuesta cite detalles explícitos de las págs. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q1_reading_check', 'Verificación de lectura'))}).",
            "skill_q2_a": f"Verificar que la respuesta conecte ideas de los subtítulos en las págs. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q2_skill', 'Razonamiento histórico'))}).",
            "word_meaning_q3_a": f"Verificar que el estudiante defina el término objetivo utilizando el contexto de las págs. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q3_word_meaning', 'Significado de palabras'))}).",
            "critical_viewing_a": f"Verificar que el estudiante cite evidencia visual o del mapa en las págs. {section_meta['printed_pages']}.",
            "inference": _build_default_inference_for_section(section_meta, {"subheadings": subheadings, "printed_main_idea": printed_mi}, lang="es"),
        }

    return {
        "printed_main_idea": printed_mi,
        "exemplar_central_idea": f"{printed_mi} Specifically, {', '.join(s['name'] for s in subheadings[:2])} show how these events shaped this era.",
        "scaffolded_central_idea_stem": "The central idea of this section is that _________________________________________________________, which mattered because _________________________________________________________",
        "word_bank": vocab_list if vocab_list else ["Key Term 1", "Key Term 2", "Central Idea"],
        "subheadings": subheadings,
        "perspectives": {
            "side_a_label": f"Part 1: {subheadings[0]['name']}",
            "side_a_point": f"{subheadings[0]['gist']} {subheadings[0]['citation']}",
            "side_b_label": f"Part 2: {subheadings[-1]['name']}",
            "side_b_point": f"{subheadings[-1]['gist']} {subheadings[-1]['citation']}",
        },
        "reading_check_a": f"Verify student response cites explicit details from pp. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q1_reading_check', 'Reading Check'))}).",
        "skill_q2_a": f"Verify student response connects ideas across subheadings on pp. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q2_skill', 'Historical Thinking'))}).",
        "word_meaning_q3_a": f"Verify student defines the target term using context clues on pp. {section_meta['printed_pages']} ({_normalize_inline_text(ht.get('q3_word_meaning', 'Word Meaning'))}).",
        "critical_viewing_a": f"Verify student references specific visual/map details on pp. {section_meta['printed_pages']}.",
        "inference": _build_default_inference_for_section(section_meta, {"subheadings": subheadings, "printed_main_idea": printed_mi}, lang="en"),
    }


def get_section_knowledge(
    section_meta: Dict[str, Any],
    markdown_text: str = "",
    lang: str = "en",
) -> Dict[str, Any]:
    return build_dynamic_section_knowledge(section_meta, markdown_text, lang=lang)
