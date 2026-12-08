#!/usr/bin/env python3
"""
Automated Textbook Grounding Verification Script (RULES.md Section 1).
Audits ALL Chapter 5 knowledge base entries, canonical TWR stems, and generated
EN/ES handouts directly against each section's actual textbook markdown passage
for chronological integrity, exact names/titles, group terminology parity,
and subheading alignment.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.curriculum.loader import (  # noqa: E402
    load_ch5_knowledge_base,
    load_vocab_canonical_data,
    read_markdown_cached,
)
from src.packet_builder import build_standalone_strategy_handout  # noqa: E402

# Entities that must NEVER appear in specific Chapter 5 sections because they are
# absent from those textbook pages or introduced in a later section.
FORBIDDEN_IN_SECTION: Dict[str, List[str]] = {
    "1.1": ["Pontiac", "10,000", "130 million", "George Grenville", "Sugar Act", "Stamp Act", "Townshend"],
    "1.2": ["Stamp Act", "Townshend", "Boston Massacre"],
    "1.3": ["Declaratory Act", "Stamp Act Congress", "Boston Massacre", "Tea Act", "Gaspee"],
    "1.4": ["174 questions", "February 1766", "House of Commons", "Wait, they"],
    "2.1": ["John Hancock", "ship Liberty", "Boston Massacre", "Tea Act"],
    "2.2": ["committees of correspondence", "committee of correspondence", "Tea Act"],
    "2.3": ["342 chests", "Gaspee", "Coercive Acts", "Intolerable Acts"],
    "2.4": ["Liberty Tree", "headquarters tent", "war tent", "field tent"],
    "3.1": ["Minutemen", "minuteman", "militias", "militia", "55 delegates", "Concord"],
    "3.2": ["700", "Charles River"],
    "3.3": [
        "Captain John Parker",
        "John Parker",
        "Minutemen",
        "Minuteman",
        "North Bridge",
        "Lexington Green",
        "Redcoats",
        "guerrilla",
        "16-mile",
        "700",
    ],
    "3.4": [
        "Major John Buttrick",
        "John Buttrick",
        "Daniel Chester French",
        "Ralph Waldo Emerson",
        "Lexington Green",
        "Minutemen",
        "militiamen",
    ],
    "4.1": ["Olive Branch", "King George III", "1,000 British"],
    "4.2": ["Dorchester Heights", "Henry Knox", "militiamen"],
    "4.3": ["Henry Knox", "Dorchester Heights", "59 cannon", "William Howe", "9,000", "500,000", "47-page"],
    "4.4": ["John Trumbull", "John Hancock", "King George III", "Sherman", "Livingston"],
    "4.5": ["Abigail Adams", "Remember the Ladies", "emancipation"],
}

# Historical terms, group labels, and proper nouns that MUST appear in a section's
# textbook markdown whenever they appear in that section's KB, TWR stems, or handouts.
PASSAGE_GROUNDED_TERMS: List[str] = [
    "minutemen",
    "minuteman",
    "militiamen",
    "militia",
    "redcoats",
    "guerrilla",
    "john parker",
    "john pitcairn",
    "john buttrick",
    "thomas preston",
    "thomas gage",
    "william prescott",
    "samuel prescott",
    "william dawes",
    "paul revere",
    "crispus attucks",
    "george grenville",
    "charles townshend",
    "patrick henry",
    "samuel adams",
    "john adams",
    "abigail adams",
    "john hancock",
    "thomas hutchinson",
    "benjamin franklin",
    "john locke",
    "james otis",
    "ethan allen",
    "benedict arnold",
    "george washington",
    "thomas paine",
    "thomas jefferson",
    "richard henry lee",
    "ralph waldo emerson",
    "daniel chester french",
    "henry knox",
    "william howe",
    "north bridge",
    "lexington green",
    "dorchester heights",
    "fort ticonderoga",
    "bunker hill",
    "breed's hill",
    "old north church",
    "charles river",
    "olive branch",
    "common sense",
    "sugar act",
    "currency act",
    "stamp act",
    "declaratory act",
    "townshend acts",
    "tea act",
    "coercive acts",
    "intolerable acts",
    "quartering act",
    "proclamation of 1763",
    "boston massacre",
    "boston tea party",
    "committee of correspondence",
    "committees of correspondence",
    "daughters of liberty",
    "sons of liberty",
    "first continental congress",
    "second continental congress",
    "liberty tree",
    "hessian",
    "drumlin",
    "earthwork",
]

TITLED_PERSON_RE = re.compile(
    r"\b(?:Captain|Major|Colonel|General|Governor|Prime Minister|Dr\.)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b"
)


def _normalize_for_match(text: str) -> str:
    """Normalizes typography and whitespace for reliable case-insensitive passage matching."""
    cleaned = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    cleaned = cleaned.replace("\u2013", "-").replace("\u2014", "-")
    # Fix known PDF OCR spacing artifacts in extracted textbook markdown (e.g., 'Tea Ac t')
    cleaned = re.sub(r"\bTea\s+Ac\s+t\b", "Tea Act", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.lower()


def _contains_whole_phrase(haystack_norm: str, needle: str) -> bool:
    needle_norm = _normalize_for_match(needle).strip()
    if not needle_norm:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(needle_norm)}(?![a-z0-9])", haystack_norm))


def _extract_actual_subheading_titles(md_text: str) -> List[str]:
    titles: List[str] = []
    for raw in re.findall(r"^####\s+\d+\.\s+(.+)$", md_text, flags=re.MULTILINE):
        t_clean = re.sub(r"\s*\((?:p\.|pp\.|pág\.|págs\.)\s*[^)]+\)\s*$", "", raw.strip(), flags=re.IGNORECASE)
        titles.append(_normalize_for_match(t_clean))
    return titles


def run_grounding_audit() -> int:
    kb = load_ch5_knowledge_base()
    vocab_data = load_vocab_canonical_data()
    cat_path = PROJECT_ROOT / "output" / "catalog.json"
    if not cat_path.exists():
        print(f"[FAIL] Missing catalog: {cat_path}")
        return 1

    catalog = json.loads(cat_path.read_text(encoding="utf-8"))
    ch5_secs = {str(s["section_code"]): s for s in catalog if s.get("chapter_num") == 5}
    errors: List[str] = []

    # 1. Audit EVERY Chapter 5 Knowledge Base section directly against its textbook markdown
    for sec_code, entry in sorted(kb.items()):
        sec_meta = ch5_secs.get(sec_code)
        if not sec_meta:
            errors.append(f"Ch5 Sec {sec_code} in KB missing from output/catalog.json")
            continue

        md_txt = read_markdown_cached(sec_meta.get("md_file", ""))
        if not md_txt.strip():
            errors.append(f"Ch5 Sec {sec_code} textbook markdown missing or empty")
            continue

        md_norm = _normalize_for_match(md_txt)
        kb_blob_raw = json.dumps(entry, ensure_ascii=False)
        kb_blob_norm = _normalize_for_match(kb_blob_raw)

        # 1a. Prohibited chronological / external entities
        for term in FORBIDDEN_IN_SECTION.get(sec_code, []):
            if _contains_whole_phrase(kb_blob_norm, term):
                errors.append(f"Ch5 Sec {sec_code} KB contains prohibited ungrounded entity: '{term}'")

        # 1b. Canonical perspectives schema check
        persp = entry.get("perspectives")
        if not isinstance(persp, dict) or not all(
            str(persp.get(k, "")).strip()
            for k in ("side_a_label", "side_a_point", "side_b_label", "side_b_point")
        ):
            errors.append(f"Ch5 Sec {sec_code} KB 'perspectives' must be a dict with side_a/side_b labels and points")

        # 1c. Exact subheading title parity against textbook markdown
        actual_subheadings = _extract_actual_subheading_titles(md_txt)
        for sh in entry.get("subheadings", []):
            sh_title = re.sub(r"\s*\((?:p\.|pp\.|pág\.|págs\.)\s*[^)]+\)\s*$", "", sh.get("name", "").strip(), flags=re.IGNORECASE)
            sh_norm = _normalize_for_match(sh_title)
            if sh_norm and sh_norm not in actual_subheadings:
                errors.append(
                    f"Ch5 Sec {sec_code} KB subheading '{sh.get('name')}' not found in textbook headings {actual_subheadings}"
                )

        # 1d. Titled historical figures (Captain/Major/Colonel/General/etc.) must exist in section markdown
        for titled_person in sorted(set(TITLED_PERSON_RE.findall(kb_blob_raw))):
            if not _contains_whole_phrase(md_norm, titled_person):
                # Allow 'Prime Minister George Grenville' if both 'prime minister' and 'george grenville' appear
                parts = titled_person.split()
                last_two = " ".join(parts[-2:])
                if not (_contains_whole_phrase(md_norm, last_two) and _contains_whole_phrase(md_norm, " ".join(parts[:-2]))):
                    errors.append(
                        f"Ch5 Sec {sec_code} KB references titled person '{titled_person}' absent from textbook passage"
                    )

        # 1e. Tracked historical terms & group labels must appear in section markdown
        for term in PASSAGE_GROUNDED_TERMS:
            if _contains_whole_phrase(kb_blob_norm, term) and not _contains_whole_phrase(md_norm, term):
                errors.append(
                    f"Ch5 Sec {sec_code} KB uses term '{term}' that does not appear in Sec {sec_code} textbook markdown"
                )

        # 1f. Audit canonical EN TWR stems for this section
        twr_stem = vocab_data.get("chapter_5_twr_stems", {}).get(sec_code, "")
        if twr_stem:
            stem_norm = _normalize_for_match(twr_stem)
            for term in FORBIDDEN_IN_SECTION.get(sec_code, []):
                if _contains_whole_phrase(stem_norm, term):
                    errors.append(f"Ch5 Sec {sec_code} TWR stem contains prohibited entity: '{term}'")
            for term in PASSAGE_GROUNDED_TERMS:
                if _contains_whole_phrase(stem_norm, term) and not _contains_whole_phrase(md_norm, term):
                    errors.append(
                        f"Ch5 Sec {sec_code} TWR stem uses term '{term}' absent from Sec {sec_code} textbook markdown"
                    )

    # 2. Audit generated handouts across EN & ES for ALL Chapter 5 sections across key strategies
    audit_strategies = (
        ("central_idea", "ci_01_subheading_gist"),
        ("reading_organizer", "read_05_compare_perspectives"),
        ("twr", "twr_because_but_so"),
    )
    for sec_code, sec_meta in sorted(ch5_secs.items()):
        md_txt = read_markdown_cached(sec_meta.get("md_file", ""))
        forbidden = FORBIDDEN_IN_SECTION.get(sec_code, [])
        if not forbidden:
            continue
        for cat, scode in audit_strategies:
            for lang in ("en", "es"):
                res = build_standalone_strategy_handout(
                    sec_meta, cat, scode, md_txt, False, lang=lang
                )
                combined_norm = _normalize_for_match(
                    res["student_standard_md"] + "\n" + res["student_scaffolded_md"] + "\n" + res["exemplar_md"]
                )
                for term in forbidden:
                    if _contains_whole_phrase(combined_norm, term):
                        errors.append(
                            f"Ch5 Sec {sec_code} [{lang}/{scode}] handout contains ungrounded entity: '{term}'"
                        )

    # 3. Verify non-Ch5 chapters never receive hardcoded Ch5 proper nouns
    non_ch5 = [s for s in catalog if s.get("chapter_num") not in (5, 6, 18)][:3]
    for sec_meta in non_ch5:
        md_txt = read_markdown_cached(sec_meta.get("md_file", ""))
        for scode in ("twr_kernel_expansion", "twr_appositives", "section_assessment"):
            res = build_standalone_strategy_handout(sec_meta, "twr", scode, md_txt, False, lang="en")
            body = res["student_standard_md"].lower()
            for leak in ("king george iii", "british imperial policies", "american colonies and great britain"):
                if leak in body:
                    errors.append(
                        f"Ch{sec_meta['chapter_num']} Sec {sec_meta['section_code']} ({scode}) leaked Ch5 phrase: '{leak}'"
                    )

    if errors:
        print(f"[FAIL] Grounding Audit found {len(errors)} violation(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("[PASS] Grounding Audit: Zero chronological, naming, terminology, or subheading violations detected across all Ch5 EN/ES sections.")
    return 0


if __name__ == "__main__":
    sys.exit(run_grounding_audit())
