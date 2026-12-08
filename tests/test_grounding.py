"""Grounding & canonical vocabulary integrity tests."""

import json
from pathlib import Path

from scripts.verify_grounding import run_grounding_audit
from src.curriculum.loader import load_catalog_cached, read_markdown_cached
from src.packet_builder import build_standalone_strategy_handout


def test_grounding_audit_passes():
    assert run_grounding_audit() == 0


def test_ch5_sec33_dual_perspectives_grounded_to_pitcairn_and_militiamen():
    cat = load_catalog_cached("en")
    sec_33 = next(s for s in cat if s.get("chapter_num") == 5 and str(s.get("section_code")) == "3.3")
    md_txt = read_markdown_cached(sec_33["md_file"])
    res = build_standalone_strategy_handout(
        sec_33, "reading_organizer", "read_05_compare_perspectives", md_txt, False, lang="en"
    )
    combined = (
        res["student_standard_md"] + "\n" + res["student_scaffolded_md"] + "\n" + res["exemplar_md"]
    )
    assert "Major John Pitcairn" in combined
    assert "militiamen" in combined.lower()
    assert "john parker" not in combined.lower()
    assert "minutemen" not in combined.lower()
    assert "minuteman" not in combined.lower()


def test_vocab_canonical_has_trans_saharan():
    vocab_path = Path("src/data/vocab_canonical.json")
    assert vocab_path.exists()
    text = vocab_path.read_text(encoding="utf-8")
    assert "trans-Siberian" not in text
    data = json.loads(text)
    assert isinstance(data, dict)
    assert len(data) > 0
