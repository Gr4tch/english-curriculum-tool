"""Whole-Section CLOZE active reading generator & text-dependent comprehension questions."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.curriculum.loader import (
    NON_BLUE_SUBHEADINGS_REGEX,
    _normalize_inline_text,
    get_cloze_stopwords,
    read_markdown_cached,
)
from src.curriculum.registry import register_strategy


def get_section_comprehension_questions(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """
    Returns two standards-aligned comprehension questions for the section reading passage.
    Uses era-neutral fallback prompts when only 1 subheading exists.
    """
    is_es = (lang == "es")
    sec_code = str(section_meta.get("section_code", ""))
    ch_num = section_meta.get("chapter_num")
    subs = [
        s for s in kb.get("subheadings", [])
        if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))
    ][:2]

    is_doi = (sec_code.upper() == "DOI" or ch_num == 18)
    if is_doi:
        sel_nums = selected_paragraphs or [1, 2]
        has_natural_rights = any(p in (1, 2) for p in sel_nums)
        has_grievances = any(3 <= p <= 29 for p in sel_nums)
        has_resolution = any(p in (30, 31, 32) for p in sel_nums)

        if is_es:
            if has_natural_rights and (has_grievances or has_resolution):
                q1 = {
                    "prompt": "¿Según la Declaración, cuáles son los derechos inalienables y de dónde obtienen los gobiernos sus justos poderes?",
                    "starter": "La Declaración explica que los derechos inalienables son... y los gobiernos obtienen sus justos poderes del...",
                    "hint": "[Manual de ciudadanía, págs. R3–R4, ¶2]",
                    "exemplar": "La Declaración afirma que entre los derechos inalienables están la Vida, la Libertad y la búsqueda de la Felicidad [págs. R3–R4, ¶2]. Los gobiernos derivan sus justos poderes del consentimiento de los gobernados, y el pueblo tiene el derecho de alterarlo o abolirlo si destruye estos fines [pág. R4, ¶2].",
                }
                if has_resolution:
                    q2 = {
                        "prompt": "¿Qué poderes específicos reclamaron los nuevos Estados Unidos como estados independientes y qué comprometieron los firmantes para apoyar la Declaración?",
                        "starter": "Como estados libres e independientes, declararon pleno poder para... y comprometieron mutuamente sus...",
                        "hint": "[Manual de ciudadanía, pág. R6, ¶32]",
                        "exemplar": "Los Estados Unidos declararon tener plena autoridad para hacer la guerra, concertar la paz, concertar alianzas y establecer comercio [pág. R6, ¶32]. Con firme confianza en la divina Providencia, comprometieron mutuamente sus vidas, sus fortunas y su sagrado honor [pág. R6, ¶32].",
                    }
                else:
                    q2 = {
                        "prompt": "¿Qué abusos específicos de poder o actos de tiranía cometidos por el rey Jorge III justificaron que las colonias declararan su independencia?",
                        "starter": "Los colonos justificaron su independencia señalando actos tiránicos como...",
                        "hint": "[Manual de ciudadanía, págs. R4–R6, ¶3–29]",
                        "exemplar": "Los colonos denunciaron graves abusos cometidos por el rey Jorge III, tales como imponer impuestos sin su consentimiento, acantonar tropas armadas en sus hogares, disolver legislaturas coloniales y hacer la guerra contra su propio pueblo [págs. R4–R6].",
                    }
            elif has_grievances:
                q1 = {
                    "prompt": "¿Qué agravios legislativos y judiciales llevaron a los colonos a declarar que el rey ejercía una tiranía absoluta?",
                    "starter": "Los colonos señalaron que el rey controlaba la ley y los tribunales al...",
                    "hint": "[Manual de ciudadanía, págs. R4–R5, ¶3–14]",
                    "exemplar": "Los colonos argumentaron que el rey bloqueaba leyes necesarias, hacía que los jueces dependieran únicamente de su voluntad y enviaba multitudes de oficiales para oprimir al pueblo [págs. R4–R5].",
                }
                q2 = {
                    "prompt": "¿De qué manera actos como el acantonamiento forzado de tropas y los impuestos sin consentimiento violaron los derechos coloniales?",
                    "starter": "El acantonamiento y los impuestos violaron los derechos coloniales porque...",
                    "hint": "[Manual de ciudadanía, pág. R5, ¶15–20]",
                    "exemplar": "Obligar a los ciudadanos a alojar soldados armados y pagar impuestos sin representación parlamentaria violaba directamente el consentimiento del pueblo y las garantías tradicionales del derecho constitucional inglés [pág. R5, ¶16–19].",
                }
            else:
                q1 = {
                    "prompt": "¿Según la Declaración, cuáles son los derechos inalienables y de dónde obtienen los gobiernos sus justos poderes?",
                    "starter": "La Declaración explica que los derechos inalienables son... y los gobiernos obtienen sus justos poderes del...",
                    "hint": "[Manual de ciudadanía, págs. R3–R4, ¶2]",
                    "exemplar": "La Declaración afirma que entre los derechos inalienables están la Vida, la Libertad y la búsqueda de la Felicidad [págs. R3–R4, ¶2]. Los gobiernos obtienen sus justos poderes del consentimiento de los gobernados [pág. R4, ¶2].",
                }
                q2 = {
                    "prompt": "¿Qué derecho tiene el pueblo siempre que cualquier forma de gobierno se vuelva destructiva para sus derechos?",
                    "starter": "Siempre que un gobierno se vuelve destructivo, el pueblo tiene el derecho y el deber de...",
                    "hint": "[Manual de ciudadanía, pág. R4, ¶2]",
                    "exemplar": "El pueblo tiene el derecho y el deber de alterar o abolir ese gobierno destructivo y de instituir un nuevo gobierno con salvaguardas para su futura seguridad y felicidad [pág. R4, ¶2].",
                }
        else:
            if has_natural_rights and (has_grievances or has_resolution):
                q1 = {
                    "prompt": "According to the Declaration, what are unalienable rights, and from where do governments derive their just powers?",
                    "starter": "The Declaration explains that unalienable rights are... and governments derive their just powers from...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "The Declaration asserts that unalienable rights include Life, Liberty, and the pursuit of Happiness, endowed by the Creator [p. R4, ¶2]. Governments derive their just powers from the consent of the governed, and the people have the right to alter or abolish government whenever it becomes destructive of these ends [p. R4, ¶2].",
                }
                if has_resolution:
                    q2 = {
                        "prompt": "What specific powers did the new United States claim as free and independent states, and what did the signers pledge to support this Declaration?",
                        "starter": "As free and independent states, they claimed full power to... and pledged to each other their...",
                        "hint": "[Citizenship Handbook, p. R7, ¶32]",
                        "exemplar": "The United States declared full authority to levy war, conclude peace, contract alliances, and establish commerce [p. R7, ¶32]. To uphold their independence with firm reliance on divine Providence, they mutually pledged their lives, fortunes, and sacred honor [p. R7, ¶32].",
                    }
                else:
                    q2 = {
                        "prompt": "What specific abuses of power or acts of tyranny by King George III justified the American colonies in declaring their independence?",
                        "starter": "The colonists justified independence by pointing out tyrannical acts such as...",
                        "hint": "[Citizenship Handbook, pp. R5–R6, ¶3–29]",
                        "exemplar": "The colonists cited severe abuses by King George III, including imposing taxes without consent, quartering troops in colonial homes, dissolving representative legislatures, and waging war against his own people [pp. R5–R6].",
                    }
            elif has_grievances:
                q1 = {
                    "prompt": "What legislative and judicial abuses led the colonists to declare that King George III was establishing an absolute tyranny?",
                    "starter": "The colonists pointed out that the king controlled lawmaking and courts by...",
                    "hint": "[Citizenship Handbook, p. R5, ¶3–14]",
                    "exemplar": "The colonists emphasized that King George III refused assent to necessary laws, made judges dependent solely upon his will, and dispatched swarms of royal officers to harass colonists [p. R5, ¶3–12].",
                }
                q2 = {
                    "prompt": "How did acts such as quartering troops and imposing taxes without consent violate colonial rights?",
                    "starter": "Quartering troops and taxing without consent violated colonial rights because...",
                    "hint": "[Citizenship Handbook, p. R6, ¶15–20]",
                    "exemplar": "Stationing standing armies in private homes during peacetime and taxing colonists without parliamentary representation directly violated their rights as free Englishmen under the British constitution [p. R6, ¶15–19].",
                }
            else:
                q1 = {
                    "prompt": "According to the Declaration, what are unalienable rights, and from where do governments derive their just powers?",
                    "starter": "The Declaration explains that unalienable rights are... and governments derive their just powers from...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "The Declaration asserts that unalienable rights include Life, Liberty, and the pursuit of Happiness, endowed by the Creator [p. R4, ¶2]. Governments derive their just powers from the consent of the governed [p. R4, ¶2].",
                }
                q2 = {
                    "prompt": "What right and duty do the people have whenever any form of government becomes destructive of their safety and happiness?",
                    "starter": "Whenever government becomes destructive, the people have the right and duty to...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "Whenever any form of government becomes destructive of these ends, it is the right of the people to alter or abolish it and institute new government that provides guards for their future security [p. R4, ¶2].",
                }
        return {"q1": q1, "q2": q2}

    if ch_num == 5 and sec_code == "1.3":
        if is_es:
            return {
                "q1": {
                    "prompt": "¿Qué gravaba la Ley del Timbre de 1765 y por qué provocó tanta indignación entre los colonos?",
                    "starter": "La Ley del Timbre gravaba productos de papel como... y los colonos protestaron porque...",
                    "hint": "[pág. 182, ¶2–4]",
                    "exemplar": "La Ley del Timbre exigía la compra de un sello fiscal obligatorio para todos los documentos de papel, incluidos periódicos y contratos legales [pág. 182, ¶2]. Los colonos se indignaron porque era un impuesto interno directo aprobado sin su consentimiento ni representación en el Parlamento [pág. 182, ¶4].",
                },
                "q2": {
                    "prompt": "¿Por qué el Parlamento británico se sintió obligado a revocar la Ley del Timbre en 1766?",
                    "starter": "El Parlamento se sintió obligado a revocar la ley porque los boicots coloniales provocaron...",
                    "hint": "[págs. 182–183, ¶6–7]",
                    "exemplar": "El Parlamento se vio obligado a revocar la Ley del Timbre porque los boicots comerciales organizados por los comerciantes y los Hijos de la Libertad causaron graves pérdidas a las empresas británicas [págs. 182–183, ¶6–7].",
                },
            }
        return {
            "q1": {
                "prompt": "What did the Stamp Act of 1765 tax, and why did it spark widespread outrage across the colonies?",
                "starter": "The Stamp Act taxed paper goods like... and colonists protested because...",
                "hint": "[p. 182, ¶2–4]",
                "exemplar": "The Stamp Act required colonists to purchase an official stamp on all paper goods including newspapers, legal documents, and playing cards [p. 182, ¶2]. Colonists were outraged because it was a direct internal tax imposed without their consent [p. 182, ¶4].",
            },
            "q2": {
                "prompt": "Why did Parliament feel obligated to repeal the Stamp Act in 1766?",
                "starter": "Parliament felt obligated to repeal the Stamp Act because colonial boycotts caused...",
                "hint": "[pp. 182–183, ¶6–7]",
                "exemplar": "Parliament felt obligated to repeal the Stamp Act because widespread nonimportation boycotts organized by colonial merchants and protests by the Sons of Liberty caused British businesses to lose massive profits [pp. 182–183, ¶6–7].",
            },
        }

    if len(subs) >= 2:
        sh0, sh1 = subs[0], subs[-1]
        cite0 = sh0.get("citation", f"[pp. {section_meta.get('printed_pages', '')}]")
        cite1 = sh1.get("citation", f"[pp. {section_meta.get('printed_pages', '')}]")
        if is_es:
            return {
                "q1": {
                    "prompt": sh0.get("say_something_q") or f"¿Cuál fue el acontecimiento o desafío principal explicado en '{sh0.get('name', '')}'?",
                    "starter": f"{sh0.get('gist', 'El acontecimiento principal fue')} porque...",
                    "hint": cite0,
                    "exemplar": f"{(sh0.get('cause', '') + ' ' + sh0.get('effect', '')).strip() or sh0.get('gist', '')} {cite0}",
                },
                "q2": {
                    "prompt": sh1.get("say_something_q") or f"¿Qué consecuencias o reacciones resultaron de lo descrito en '{sh1.get('name', '')}'?",
                    "starter": f"{sh1.get('gist', 'Como resultado')} porque...",
                    "hint": cite1,
                    "exemplar": f"{(sh1.get('cause', '') + ' ' + sh1.get('effect', '')).strip() or sh1.get('gist', '')} {cite1}",
                },
            }
        return {
            "q1": {
                "prompt": sh0.get("say_something_q") or f"What was the most important development explained under '{sh0.get('name', '')}'?",
                "starter": f"{sh0.get('gist', 'The main development occurred')} because...",
                "hint": cite0,
                "exemplar": f"{(sh0.get('cause', '') + ' ' + sh0.get('effect', '')).strip() or sh0.get('gist', '')} {cite0}",
            },
            "q2": {
                "prompt": sh1.get("say_something_q") or f"What key consequences or reactions resulted from what occurred in '{sh1.get('name', '')}'?",
                "starter": f"{sh1.get('gist', 'As a result')} because...",
                "hint": cite1,
                "exemplar": f"{(sh1.get('cause', '') + ' ' + sh1.get('effect', '')).strip() or sh1.get('gist', '')} {cite1}",
            },
        }

    # Era-neutral fallback for 1-subheading sections across all 18 chapters
    pp = section_meta.get("printed_pages", "")
    sec_title = section_meta.get("title", "")
    if is_es:
        return {
            "q1": {
                "prompt": f"¿Cuál fue el acontecimiento histórico fundamental descrito en '{sec_title}'?",
                "starter": "El acontecimiento fundamental descrito fue...",
                "hint": f"[págs. {pp}]",
                "exemplar": kb.get("printed_main_idea", "Los acontecimientos marcaron este período.") + f" [págs. {pp}]",
            },
            "q2": {
                "prompt": f"¿Por qué fueron importantes los acontecimientos de '{sec_title}' para las personas y la nación en esa época?",
                "starter": "Estos acontecimientos fueron importantes porque...",
                "hint": f"[págs. {pp}]",
                "exemplar": kb.get("exemplar_central_idea", "Estos acontecimientos provocaron cambios importantes.") + f" [págs. {pp}]",
            },
        }
    return {
        "q1": {
            "prompt": f"What was the primary historical development described in '{sec_title}'?",
            "starter": "The primary development described was...",
            "hint": f"[pp. {pp}]",
            "exemplar": kb.get("printed_main_idea", "Key developments shaped this historical period.") + f" [pp. {pp}]",
        },
        "q2": {
            "prompt": f"Why were the events in '{sec_title}' significant for the people and nation during this era?",
            "starter": "These events were significant because...",
            "hint": f"[pp. {pp}]",
            "exemplar": kb.get("exemplar_central_idea", "These developments led to lasting historical changes.") + f" [pp. {pp}]",
        },
    }


def build_whole_section_cloze_content(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    markdown_text: str = "",
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
    cloze_density: str = "standard",
    compact_half_page: bool = False,
    compact_max_words: int = 165,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Extracts the section reading passage and generates a CLOZE active reading activity."""
    is_es = (lang == "es")
    stopwords = get_cloze_stopwords(lang)

    if not markdown_text and section_meta.get("md_file"):
        markdown_text = read_markdown_cached(section_meta["md_file"])

    vocab_words = set()
    for v in section_meta.get("official_vocab", []):
        w = v.get("word", "")
        if w:
            for subw in re.findall(r"\b[A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+\b", w):
                if len(subw) >= 4 and subw.lower() not in stopwords:
                    vocab_words.add(subw.lower())
    for w in kb.get("word_bank", []):
        for subw in re.findall(r"\b[A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+\b", w):
            if len(subw) >= 4 and subw.lower() not in stopwords:
                vocab_words.add(subw.lower())

    passage_part = markdown_text or ""
    if is_es:
        if "### Lectura de la sección" in passage_part:
            passage_part = passage_part.split("### Lectura de la sección", 1)[1]
        elif "### Section Reading Passage" in passage_part:
            passage_part = passage_part.split("### Section Reading Passage", 1)[1]
        if "\n---" in passage_part:
            passage_part = passage_part.split("\n---", 1)[0]
        elif "### Preguntas" in passage_part:
            passage_part = passage_part.split("### Preguntas", 1)[0]
    else:
        if "### Section Reading Passage" in passage_part:
            passage_part = passage_part.split("### Section Reading Passage", 1)[1]
        if "\n---" in passage_part:
            passage_part = passage_part.split("\n---", 1)[0]
        elif "### Built-In" in passage_part:
            passage_part = passage_part.split("### Built-In", 1)[0]

    sh_blocks = re.findall(
        r"####\s+(\d+\.[\s\S]+?\([^\)]+\))\n(.*?)(?=(?:\n####\s+\d+\.|\n---|\Z))",
        passage_part,
        flags=re.DOTALL,
    )

    activity_sh_regex = re.compile(
        r"\b(FORM AND SUPPORT OPINIONS|MAKE PREDICTIONS|ANALYZE VISUALS|ANALYZE LANGUAGE USE|"
        r"MAKE CONNECTIONS|CURATING HISTORY|REVIEW|WRITE|THINK LIKE A GEOLOGIST|THINK LIKE A GEOGRAPHER)\b",
        re.IGNORECASE,
    )
    sidebar_artifact_regex = re.compile(
        r"^(?:The Proclamation of 1763|Territories and Colonies|La Proclamación de 1763|Territorios y colonias|"
        r"Museum of Fine Arts|Paul Revere was a father|The Sons of Liberty Bowl|Sons of Liberty Bowl Commissioned|"
        r"It is his only finished portrait|In the same year that Paul Revere|Printing Common Sense|Printing Press).*$",
        re.MULTILINE,
    )

    parsed_sections = []
    if sh_blocks:
        for sh_title, sh_body in sh_blocks:
            clean_sh = re.sub(r"\s+", " ", sh_title).strip()
            if NON_BLUE_SUBHEADINGS_REGEX.search(clean_sh) or activity_sh_regex.search(clean_sh):
                continue
            p_list = []
            for p in sh_body.strip().split("\n\n"):
                p_str = p.strip()
                m = re.match(r"^\*\*\[¶(\d+)\]\*\*\s*(.*)", p_str, flags=re.DOTALL)
                if m:
                    pnum, ptext = m.group(1), m.group(2).strip()
                else:
                    pnum, ptext = str(len(p_list) + 1), p_str
                ptext = _normalize_inline_text(sidebar_artifact_regex.sub("", ptext).strip())
                if (
                    len(ptext) > 25
                    and not ptext.startswith("In 1767, they refused to retract")
                    and not ptext.startswith("In the same year that Paul Revere")
                    and not ptext.startswith("Copley's decision to represent")
                ):
                    p_list.append((pnum, ptext))
            if p_list:
                parsed_sections.append((clean_sh, p_list))
    else:
        for s in kb.get("subheadings", []):
            if NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", "")) or activity_sh_regex.search(s.get("name", "")):
                continue
            p_text = f"{s.get('cause', '')} {s.get('effect', '')} {s.get('gist', '')}".strip()
            if p_text:
                parsed_sections.append((s.get("name", "Reading Section"), [("1", p_text)]))

    if not parsed_sections:
        parsed_sections.append((section_meta.get("title", "Section Reading"), [("1", kb.get("printed_main_idea", "Historical reading text."))]))

    all_paras_flat = [
        (sh_idx, sh_title, pnum, ptext)
        for sh_idx, (sh_title, p_list) in enumerate(parsed_sections)
        for pnum, ptext in p_list
    ]

    is_doi = (str(section_meta.get("section_code", "")).upper() == "DOI" or section_meta.get("chapter_num") == 18)
    if is_doi:
        sel_set = set(int(p) for p in (selected_paragraphs or [1, 2]))
        filtered = [p for p in all_paras_flat if int(p[2]) in sel_set]
        if filtered:
            all_paras_flat = filtered

    if compact_half_page and all_paras_flat:
        def _para_vocab_score(text: str) -> int:
            low = text.lower()
            hits = sum(3 for vw in vocab_words if vw in low)
            proper = len(re.findall(r"(?<!^)\b[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{3,}\b", text))
            return hits + min(6, proper)

        def _trim_to_sentence_budget(text: str, word_budget: int) -> str:
            if len(text.split()) <= word_budget:
                return text
            kept: List[str] = []
            w_count = 0
            for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
                sw = len(sent.split())
                if kept and (w_count + sw) > word_budget:
                    break
                kept.append(sent)
                w_count += sw
            return " ".join(kept).strip() if kept else text

        by_sh: Dict[int, List[Tuple[int, str, str, str]]] = {}
        for item in all_paras_flat:
            by_sh.setdefault(item[0], []).append(item)

        sh_order = list(by_sh.keys())[:2]
        picked_raw: List[Tuple[int, str, str, str]] = []
        if len(sh_order) >= 2:
            per_sh_budget = max(55, compact_max_words // 2)
            for s_idx in sh_order:
                best_p = max(by_sh[s_idx], key=lambda x: (_para_vocab_score(x[3]), min(110, len(x[3].split()))))
                picked_raw.append((best_p[0], best_p[1], best_p[2], _trim_to_sentence_budget(best_p[3], per_sh_budget)))
        else:
            remaining_words = compact_max_words
            for item in by_sh[sh_order[0]][:2]:
                if remaining_words < 35 and picked_raw:
                    break
                trimmed = _trim_to_sentence_budget(item[3], remaining_words)
                picked_raw.append((item[0], item[1], item[2], trimmed))
                remaining_words -= len(trimmed.split())

        if picked_raw:
            all_paras_flat = picked_raw

    total_words = sum(len(p[3].split()) for p in all_paras_flat)
    is_intensive = (cloze_density.lower() == "intensive") and not compact_half_page
    is_single_page = compact_half_page or (total_words <= 180 and len(all_paras_flat) <= 2 and not is_intensive)

    if compact_half_page:
        target_blanks = min(10, max(5, round(total_words / 17)))
    elif is_single_page:
        target_blanks = min(20, max(6, round(total_words / 16)))
    else:
        target_blanks = 40 if is_intensive else 20

    if target_blanks < len(all_paras_flat):
        counts = [0] * len(all_paras_flat)
        ranked = sorted(range(len(all_paras_flat)), key=lambda i: -len(all_paras_flat[i][3].split()))
        for i in range(min(target_blanks, len(all_paras_flat))):
            counts[ranked[i]] = 1
    else:
        divisor = 17 if compact_half_page else (14 if (is_single_page and is_intensive) else (18 if is_intensive else 35))
        counts = [max(1, round(len(ptext.split()) / divisor)) for _, _, _, ptext in all_paras_flat]
        diff = target_blanks - sum(counts)
        max_iters = 1000
        idx = 0
        while diff != 0 and counts and max_iters > 0:
            max_iters -= 1
            if diff > 0:
                counts[idx % len(counts)] += 1
                diff -= 1
            elif counts[idx % len(counts)] > 1:
                counts[idx % len(counts)] -= 1
                diff += 1
            elif all(c <= 1 for c in counts):
                break
            idx += 1

    used_words = set()
    answers_list = []
    detailed_answers = []
    processed_paras = {}

    token_regex = re.compile(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+)\b")
    min_char_dist = 18 if compact_half_page else (16 if is_intensive else 25)
    blank_line = "_______________" if (is_intensive or compact_half_page) else "____________________"

    for (sh_idx, sh_title, pnum, ptext), n_blanks in zip(all_paras_flat, counts):
        tokens = list(token_regex.finditer(ptext))
        scored = []
        for m in tokens:
            w = m.group(1)
            wl = w.lower()
            if wl in stopwords or len(w) < 4 or w.isdigit() or wl in used_words:
                continue
            score = 1
            if any(wl == vw or wl.rstrip("s") == vw.rstrip("s") for vw in vocab_words):
                score += 15
            if w[0].isupper() and m.start() > 0:
                score += 4
            if len(w) >= 7:
                score += 2
            scored.append((score, m.start(), m.end(), w))

        scored.sort(key=lambda x: -x[0])
        chosen = []
        for _, st, en, w in scored:
            if len(chosen) >= n_blanks:
                break
            if w.lower() in used_words or any(abs(st - c[0]) < min_char_dist for c in chosen):
                continue
            chosen.append((st, en, w))
            used_words.add(w.lower())

        if len(chosen) < n_blanks:
            for m in tokens:
                if len(chosen) >= n_blanks:
                    break
                w = m.group(1)
                wl = w.lower()
                if wl in stopwords or len(w) < 4 or w.isdigit():
                    continue
                if any(w.lower() == c[2].lower() for c in chosen):
                    continue
                st, en = m.start(), m.end()
                if any(abs(st - c[0]) < min_char_dist for c in chosen):
                    continue
                chosen.append((st, en, w))

        chosen.sort(key=lambda x: x[0], reverse=True)
        stud_text, exem_text = ptext, ptext
        for st, en, w in chosen:
            stud_text = stud_text[:st] + blank_line + stud_text[en:]
            exem_text = exem_text[:st] + f"**{w}**" + exem_text[en:]

        for _, _, w in sorted(chosen, key=lambda x: x[0]):
            answers_list.append((w, sh_title, pnum))
            detailed_answers.append((w, sh_title, pnum, sh_idx))

        processed_paras[(sh_idx, pnum)] = (stud_text, exem_text)

    def render_passage_page(items, is_exemplar=False, is_p2=False, ref_p1_items=None):
        blocks = []
        cur_sh = None
        for s_idx, sh_title, pnum, _ in items:
            if sh_title != cur_sh:
                cur_sh = sh_title
                label = f"### {cur_sh}"
                if is_p2 and ref_p1_items and any(prev_sh == cur_sh for _, prev_sh, _, _ in ref_p1_items):
                    label += " (Continuación)" if is_es else " (Continued)"
                blocks.append(label)
            stud_p, exem_p = processed_paras[(s_idx, pnum)]
            blocks.append(f"**[¶{pnum}]** {exem_p if is_exemplar else stud_p}")
        return "\n\n".join(blocks)

    # Lightweight O(N) precomputed unit split (P2 reserves ~9.5 units for the 2 comprehension questions)
    if is_single_page:
        p1_items, p2_items = all_paras_flat, []
    elif len(all_paras_flat) >= 4:
        para_units = [max(1.0, len(processed_paras[(s_i, pn)][0]) / 95.0) for s_i, _, pn, _ in all_paras_flat]
        p1_overhead = 5.5
        p2_overhead = 12.0  # word bank + 2 comprehension questions
        total_u = sum(para_units)
        best_cand = max(1, len(all_paras_flat) // 2)
        best_diff = 999.0
        running_u = 0.0
        for idx_p in range(1, len(all_paras_flat)):
            running_u += para_units[idx_p - 1]
            p1_u = p1_overhead + running_u
            p2_u = p2_overhead + (total_u - running_u)
            diff = abs(p1_u - p2_u)
            if diff < best_diff:
                best_diff = diff
                best_cand = idx_p
        p1_items = all_paras_flat[:best_cand]
        p2_items = all_paras_flat[best_cand:]
    else:
        mid = max(1, len(all_paras_flat) // 2)
        p1_items, p2_items = all_paras_flat[:mid], all_paras_flat[mid:]

    p1_student_md = render_passage_page(p1_items, is_exemplar=False, is_p2=False)
    p2_student_md = render_passage_page(p2_items, is_exemplar=False, is_p2=True, ref_p1_items=p1_items) if p2_items else ""
    p1_exemplar_md = render_passage_page(p1_items, is_exemplar=True, is_p2=False)
    p2_exemplar_md = render_passage_page(p2_items, is_exemplar=True, is_p2=True, ref_p1_items=p1_items) if p2_items else ""

    p1_paras_set = {(s_idx, str(pn)) for s_idx, _, pn, _ in p1_items}
    p2_paras_set = {(s_idx, str(pn)) for s_idx, _, pn, _ in p2_items}

    p1_answers = [w for w, _, pn, s_idx in detailed_answers if (s_idx, str(pn)) in p1_paras_set]
    p2_answers = [w for w, _, pn, s_idx in detailed_answers if (s_idx, str(pn)) in p2_paras_set]

    p1_word_bank = sorted(set(p1_answers), key=str.lower)
    p2_word_bank = sorted(set(p2_answers), key=str.lower)
    sorted_word_bank = sorted({w for w, _, _ in answers_list}, key=str.lower)

    keys = []
    for idx, (w, sh, pn) in enumerate(answers_list, 1):
        clean_sh = re.sub(r"\s*\([^)]*\)", "", sh).strip()
        keys.append(f"{idx}. {w} ({clean_sh}, ¶{pn})")

    comp_qs = get_section_comprehension_questions(section_meta, kb, lang=lang, selected_paragraphs=selected_paragraphs)

    return {
        "is_single_page": is_single_page,
        "cloze_density": cloze_density,
        "target_blanks": target_blanks,
        "total_blanks": len(answers_list),
        "selected_para_nums": [int(p[2]) for p in all_paras_flat],
        "p1_student_md": p1_student_md,
        "p2_student_md": p2_student_md,
        "p1_exemplar_md": p1_exemplar_md,
        "p2_exemplar_md": p2_exemplar_md,
        "word_bank": sorted_word_bank,
        "p1_word_bank": p1_word_bank,
        "p2_word_bank": p2_word_bank,
        "keys": keys,
        "answers_list": answers_list,
        "comp_qs": comp_qs,
    }


@register_strategy("read_06_whole_section_cloze", category="reading_organizer", standard="CCSS RH.6-8.4", height_units=(13.5, 14.5))
def _handle_read_06(ctx: Dict[str, Any]) -> Tuple[str, List[str]]:
    from src.curriculum.strategies.reading import render_reading_organizer_component

    return render_reading_organizer_component(
        ctx["section_meta"], ctx["kb"], "read_06_whole_section_cloze", "mode_01_partner_chunk", ctx["is_scaffolded"], lang=ctx["lang"]
    )
