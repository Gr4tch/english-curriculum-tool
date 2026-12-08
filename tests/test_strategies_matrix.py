"""Parametrized matrix tests across all 25 curriculum strategies."""

import re
from pathlib import Path
import pytest

from src.packet_builder import build_standalone_strategy_handout
from src.strategy_thumbnails import ALL_STRATEGY_TILES

CATEGORY_MAP = {
    "Central Idea": "central_idea",
    "Anti-Copycat": "anti_copycat",
    "Active Reading": "reading_organizer",
    "The Writing Revolution": "twr",
    "Writing (TWR)": "twr",
    "Vocabulary": "vocab",
    "Assessment": "assessment",
}

STRATEGY_CASES = [
    (CATEGORY_MAP.get(tile.get("category", ""), "central_idea"), tile["code"])
    for tile in ALL_STRATEGY_TILES
] + [("twr", "twr_spo")]

CH5_SEC_1_1 = {
    "chapter_num": 5,
    "section_code": "1.1",
    "title": "Limits on Freedom",
    "printed_pages": "140-142",
    "start_page": 140,
    "end_page": 142,
    "printed_main_idea": (
        "After the French and Indian War, Britain faced huge debts and began "
        "taxing the colonies to pay for their defense."
    ),
    "official_vocab": [
        {"word": "Boycott", "definition": "Refusal to buy certain goods as a form of protest"},
        {"word": "Revenue", "definition": "Incoming money collected by a government through taxes"},
    ],
    "md_file": "output/markdown/Ch05_Sec1.1_Limits_on_Freedom.md",
}

NON_CH5_EMPTY_VOCAB = {
    "chapter_num": 12,
    "section_code": "1.1",
    "title": "The Road to War",
    "printed_pages": "380-383",
    "start_page": 380,
    "end_page": 383,
    "printed_main_idea": (
        "Rising sectional tensions over slavery and states' rights divided the "
        "United States during the 1850s."
    ),
    "official_vocab": [],
    "md_file": "",
}

CH18_DOI = {
    "chapter_num": 18,
    "section_code": "DOI",
    "title": "Declaration of Independence",
    "printed_pages": "R4-R7",
    "start_page": "R4",
    "end_page": "R7",
    "printed_main_idea": (
        "The Declaration of Independence states that all people have natural rights "
        "and that governments derive their power from the consent of the governed."
    ),
    "official_vocab": [
        {"word": "Unalienable", "definition": "Rights that cannot be taken away or denied"},
    ],
    "md_file": "",
}

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+"
)
CH5_PROPER_NOUNS = ("Stamp Act", "Boston Tea Party", "Quartering Act", "Pontiac", "Sugar Act")


def _read_md_if_exists(meta: dict) -> str:
    md_file = meta.get("md_file", "")
    if md_file and Path(md_file).exists():
        return Path(md_file).read_text(encoding="utf-8")
    return ""


@pytest.mark.parametrize("cat,code", STRATEGY_CASES)
@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("is_scaffolded", [False, True])
@pytest.mark.parametrize("section_meta", [CH5_SEC_1_1, NON_CH5_EMPTY_VOCAB, CH18_DOI], ids=["ch5", "ch12_empty_vocab", "ch18_doi"])
def test_strategy_handout_matrix(cat, code, lang, is_scaffolded, section_meta):
    md_text = _read_md_if_exists(section_meta)
    result = build_standalone_strategy_handout(
        section_meta,
        cat,
        code,
        markdown_text=md_text,
        is_scaffolded=is_scaffolded,
        lang=lang,
    )
    assert isinstance(result, dict)
    student_key = "student_scaffolded_md" if is_scaffolded else "student_standard_md"
    for key in (student_key, "exemplar_md"):
        content = result.get(key, "")
        assert content and content.strip(), f"{code} ({lang}, scaffolded={is_scaffolded}) produced empty {key}"
        assert not EMOJI_RE.search(content), f"{code} ({lang}) leaked emoji in {key}"
        # Zero orphaned colons on a line by themselves or trailing "Prompt:" with no follow-up
        assert not re.search(r"^\s*:\s*$", content, re.MULTILINE), f"{code} leaked orphaned colon in {key}"
        # Zero raw HTML tags that are not intentional div/span/table/style or raw LaTeX/template vars
        assert not re.search(r"\$\$[^$]+\$\$", content), f"{code} leaked LaTeX in {key}"
        assert not re.search(r"\{(?:section|chapter|word|prompt|term)\}", content), f"{code} leaked template var in {key}"
        if section_meta["chapter_num"] != 5:
            for noun in CH5_PROPER_NOUNS:
                assert noun not in content, f"Non-Ch5 section leaked Ch5 proper noun '{noun}' in {code} {key}"
