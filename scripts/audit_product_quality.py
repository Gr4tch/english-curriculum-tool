"""
Automated Curriculum Product Quality & Completeness Audit Script.
Audits the curriculum database, vocabulary definitions, and strategy worksheets
to ensure 100% complete content with zero missing definitions or empty prompts.
"""

import sys
import json
import re
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.packet_builder import (
    build_standalone_strategy_handout,
    build_multi_section_strategy_handout,
)
from src.preview_renderer import format_booklet_for_web
from src.strategy_thumbnails import ALL_STRATEGY_TILES


def audit_catalog_vocab_completeness(catalog_path: str = "output/catalog.json", min_def_len: int = 5) -> int:
    """Verifies that 100% of vocabulary entries have non-empty definitions."""
    p = Path(catalog_path)
    if not p.exists():
        print(f"[FAIL] Catalog not found: {catalog_path}")
        return 1

    cat = json.loads(p.read_text(encoding="utf-8"))
    errors = []
    total_vocab = 0

    for s in cat:
        sec_code = s.get("section_code", "?")
        ch_num = s.get("chapter_num", "?")
        for v in s.get("official_vocab", []):
            total_vocab += 1
            word = v.get("word", "").strip()
            defn = (v.get("definition") or "").strip()
            if not word:
                errors.append(f"Ch {ch_num} Sec {sec_code}: Vocabulary item has empty word!")
            elif not defn or len(defn) < min_def_len:
                errors.append(f"Ch {ch_num} Sec {sec_code}: Word '{word}' has missing or short definition ('{defn}')")

    if errors:
        print(f"[FAIL] Catalog Vocab Audit: Found {len(errors)} missing definitions out of {total_vocab} entries:")
        for err in errors[:10]:
            print(f"  - {err}")
        return len(errors)

    print(f"[PASS] Catalog Vocab Audit: All {total_vocab} vocabulary entries have valid, complete definitions.")
    return 0


def audit_vocab_index_completeness(vocab_idx_path: str = "output/vocab_index.json") -> int:
    """Verifies that vocab_index.json contains zero empty definitions."""
    p = Path(vocab_idx_path)
    if not p.exists():
        print(f"[FAIL] Vocab index not found: {vocab_idx_path}")
        return 1

    v_data = json.loads(p.read_text(encoding="utf-8"))
    errors = []
    total_entries = 0

    for ch_key, items in v_data.get("by_chapter", {}).items():
        for v in items:
            total_entries += 1
            word = v.get("word", "")
            defn = (v.get("definition") or "").strip()
            if not defn or len(defn) < 10:
                errors.append(f"Chapter {ch_key}: Word '{word}' has short/empty definition ('{defn}')")

    if errors:
        print(f"[FAIL] Vocab Index Audit: Found {len(errors)} missing definitions out of {total_entries} entries:")
        for err in errors[:10]:
            print(f"  - {err}")
        return len(errors)

    print(f"[PASS] Vocab Index Audit: All {total_entries} entries in by_chapter have valid definitions.")
    return 0


def audit_vocabulary_practice_generation() -> int:
    """Audits vocabulary practice generation across chapters for prompts and scaffolding."""
    cat = json.loads(Path("output/catalog.json").read_text(encoding="utf-8"))
    errors = []

    # Test key sections across chapters
    test_sections = [s for s in cat if s.get("official_vocab")][:10]

    for sec in test_sections:
        sec_code = sec.get("section_code", "?")
        md_p = Path(sec.get("md_file", ""))
        raw_md = md_p.read_text(encoding="utf-8") if md_p.exists() else ""

        handout = build_standalone_strategy_handout(
            section_meta=sec,
            strategy_category="vocab",
            strategy_code="vocab_deep_dive",
            markdown_text=raw_md,
            is_scaffolded=False,
        )

        std_md = handout["student_standard_md"]
        scaf_md = handout["student_scaffolded_md"]

        # Check 1: Standard edition must NOT have Word Bank
        if "Word Bank:" in std_md:
            errors.append(f"Sec {sec_code}: Standard edition contains Word Bank (should be at-level retrieval)")

        # Check 2: Scaffolded edition MUST have Word Bank
        if "Word Bank:" not in scaf_md:
            errors.append(f"Sec {sec_code}: Scaffolded edition missing Word Bank")

        # Check 3: Zero empty colons (orphan colons like ':\n' or ':  \n')
        if re.search(r'__+\s*:\s*(?:\n|$)', std_md) or re.search(r'__+\s*:\s*(?:\n|$)', scaf_md):
            errors.append(f"Sec {sec_code}: Found empty clue line ending with colon!")

        # Check 4: Neither standard nor scaffolded edition should have first-letter giveaways
        if re.search(r'\d+\.\s+[A-Za-z]_+', scaf_md):
            errors.append(f"Sec {sec_code}: Scaffolded edition contains first-letter giveaway on blanks")
        if re.search(r'\d+\.\s+[A-Za-z]_+', std_md):
            errors.append(f"Sec {sec_code}: Standard edition contains first-letter giveaway on blanks")

        # Check 5: Both editions must have clean, unassisted fill-in blanks
        if not re.search(r'\d+\.\s+_{10,}\s*:\s*\S+', scaf_md):
            errors.append(f"Sec {sec_code}: Scaffolded edition missing clean blank lines")
        if not re.search(r'\d+\.\s+_{10,}\s*:\s*\S+', std_md):
            errors.append(f"Sec {sec_code}: Standard edition missing clean blank lines")

        # Check 6: Zero fallback or generic placeholder definitions
        for placeholder in ["Key historical concept", "defined in context", "defined in section reading"]:
            if placeholder.lower() in scaf_md.lower() or placeholder.lower() in std_md.lower():
                errors.append(f"Sec {sec_code}: Found placeholder text '{placeholder}' in vocabulary handout!")

        # Check 7: Badge styling in rendered HTML
        std_html = format_booklet_for_web(std_md)
        scaf_html = format_booklet_for_web(scaf_md)

        if "ws-badge-blue" not in std_html:
            errors.append(f"Sec {sec_code}: Standard edition HTML missing ws-badge-blue")
        if "ws-badge-amber" not in scaf_html:
            errors.append(f"Sec {sec_code}: Scaffolded edition HTML missing ws-badge-amber")
        if "Scaffolded Edition</span>" in scaf_html:
            errors.append(f"Sec {sec_code}: Scaffolded edition contains redundant rectangular badge")

    # Specific check for Proclamation of 1763 in Section 5.1
    sec_51 = next((s for s in cat if str(s.get("section_code")) in ("5.1", "5.1.1", "1.1") and s.get("chapter_num") == 5), None)
    if sec_51:
        h51 = build_standalone_strategy_handout(sec_51, "vocab", "vocab_deep_dive")
        if "forbidding American colonists from settling west" not in h51["student_standard_md"]:
            errors.append("Section 5.1: Standard vocabulary handout missing authentic Proclamation of 1763 definition!")
        if "forbidding American colonists from settling west" not in h51["student_scaffolded_md"]:
            errors.append("Section 5.1: Scaffolded vocabulary handout missing authentic Proclamation of 1763 definition!")

    if errors:
        print(f"[FAIL] Vocabulary Generation Audit: Found {len(errors)} defects:")
        for err in errors:
            print(f"  - {err}")
        return len(errors)

    print(f"[PASS] Vocabulary Generation Audit: Passed for all {len(test_sections)} test sections.")
    return 0


def audit_twr_because_but_so_strategy() -> int:
    """Audits TWR 'Because, But, So' sentence expansion strategy across chapters for prompt cleanliness."""
    cat = json.loads(Path("output/catalog.json").read_text(encoding="utf-8"))
    errors = []

    # Sample sections across diverse chapters
    sample_sections = [
        s for s in cat
        if s.get("chapter_num") in [1, 2, 5, 6, 8]
    ][:12]

    for sec in sample_sections:
        sec_code = sec.get("section_code", "?")
        ch_num = sec.get("chapter_num", "?")
        sec_title = sec.get("title", "")
        md_p = Path(sec.get("md_file", ""))
        raw_md = md_p.read_text(encoding="utf-8") if md_p.exists() else ""

        handout = build_standalone_strategy_handout(
            section_meta=sec,
            strategy_category="twr",
            strategy_code="twr_because_but_so",
            markdown_text=raw_md,
            is_scaffolded=False,
        )

        std_md = handout["student_standard_md"]
        lines = [line.strip() for line in std_md.splitlines() if re.match(r"^\d+\.", line.strip())]

        for item_idx, line in enumerate(lines, 1):
            # Check 1: Must NOT contain "In Section X.X" in question prompt
            if re.search(r"In Section \d+", line, flags=re.IGNORECASE):
                errors.append(f"Ch {ch_num} Sec {sec_code}: Prompt contains redundant 'In Section' prefix: '{line}'")

            # Check 2: Must NOT repeat section title in prompt
            if sec_title and f"({sec_title})" in line:
                errors.append(f"Ch {ch_num} Sec {sec_code}: Prompt contains redundant section title '({sec_title})': '{line}'")

            # Check 3: Sentence stem must start with capital letter
            m = re.match(r"^\d+\.\s+([A-Za-z])", line)
            if m and not m.group(1).isupper():
                errors.append(f"Ch {ch_num} Sec {sec_code}: Prompt stem starts with lowercase letter '{m.group(1)}': '{line}'")

        # Check 4: Rendered HTML must not have orphan dot after solid line
        std_html = format_booklet_for_web(std_md)
        if "ws-solid-line\"></div>." in std_html or "ws-solid-line\"></div>\n." in std_html:
            errors.append(f"Ch {ch_num} Sec {sec_code}: Rendered HTML contains orphan period after solid line!")

    # Specific check for Ch 5 Sec 1.1
    sec_51 = next((s for s in cat if str(s.get("section_code")) in ("5.1", "5.1.1", "1.1") and s.get("chapter_num") == 5), None)
    if sec_51:
        h51 = build_standalone_strategy_handout(sec_51, "twr", "twr_because_but_so")
        md51 = h51["student_standard_md"]
        if "1. Tensions grew between Britain and the colonies **because**" not in md51:
            errors.append("Ch 5 Sec 1.1: Missing authentic capitalized stem 'Tensions grew between Britain and the colonies because'")
        if "In Section 1.1" in md51:
            errors.append("Ch 5 Sec 1.1: Still contains 'In Section 1.1' in prompt text")
        if "(Limits on Freedom)" in md51:
            errors.append("Ch 5 Sec 1.1: Still contains '(Limits on Freedom)' in question prompts")

    if errors:
        print(f"[FAIL] TWR Because/But/So Audit: Found {len(errors)} defects:")
        for err in errors:
            print(f"  - {err}")
        return len(errors)

    print(f"[PASS] TWR Because/But/So Audit: Passed across {len(sample_sections)} sample sections.")
    return 0


def audit_all_strategies_formatting() -> int:
    """
    Audits all 24 strategy templates across English & Spanish, Standard & Scaffolded editions,
    and both curated (Ch 5) and dynamically extracted (Ch 6) chapters for:
      - Zero broken Markdown tables (split rows, empty tbody, raw pipe leaks)
      - Full-width writing lines inside table cells and open-ended prompts (no tiny inline blanks)
      - Zero raw markdown syntax or unrendered checkboxes
      - Zero orphan trailing periods after writing lines
      - Proper language localization (no hardcoded English 'Directions' in Spanish handouts)
    """
    cat = json.loads(Path("output/catalog.json").read_text(encoding="utf-8"))
    sec_51 = next((s for s in cat if s.get("chapter_num") == 5 and str(s.get("section_code")) == "1.1"), None)
    sec_52 = next((s for s in cat if s.get("chapter_num") == 5 and str(s.get("section_code")) == "1.2"), None)
    sec_61 = next((s for s in cat if s.get("chapter_num") == 6 and str(s.get("section_code")) == "1.1"), None)
    sec_62 = next((s for s in cat if s.get("chapter_num") == 6 and str(s.get("section_code")) == "1.2"), None)

    test_groups = []
    if sec_51 and sec_52:
        test_groups.append(("Ch5", [sec_51, sec_52]))
    if sec_61 and sec_62:
        test_groups.append(("Ch6", [sec_61, sec_62]))

    category_map = {
        "Central Idea": "central_idea",
        "Anti-Copycat": "anti_copycat",
        "Active Reading": "reading_organizer",
        "The Writing Revolution": "twr",
        "Writing (TWR)": "twr",
        "Vocabulary": "vocab",
        "Assessment": "assessment",
        "Critical Thinking": "critical_thinking",
    }

    full_width_table_strategies = {
        "ci_02_box_and_bullets",
        "read_01_cause_effect",
        "ro_02_multi_section_cause_effect",
        "read_04_sequence_timeline",
        "crit_03_problem_solution",
    }
    full_width_open_strategies = {
        "ci_01_subheading_gist",
        "twr_because_but_so",
        "twr_subordinating",
        "twr_kernel_expansion",
        "crit_01_read_and_infer_focus",
        "crit_02_read_and_infer_menu",
    }

    errors = []
    checked_count = 0

    for tile in ALL_STRATEGY_TILES:
        code = tile["code"]
        cat_key = category_map.get(tile.get("category", ""), "central_idea")
        for grp_lbl, secs in test_groups:
            for lang in ("en", "es"):
                if code == "ro_02_multi_section_cause_effect":
                    handout = build_multi_section_strategy_handout(secs, strategy_code=code, lang=lang)
                else:
                    handout = build_standalone_strategy_handout(secs[0], cat_key, code, lang=lang)

                for ed_key in ("student_standard_md", "student_scaffolded_md", "exemplar_md"):
                    raw_md = handout.get(ed_key, "")
                    if not raw_md:
                        continue
                    checked_count += 1
                    ctx = f"{code} [{grp_lbl} {lang} {ed_key}]"
                    html = format_booklet_for_web(raw_md)
                    body = re.sub(r"<style>.*?</style>", "", html, flags=re.DOTALL)

                    # 1. Zero split Markdown table rows in raw markdown
                    for raw_ln in raw_md.splitlines():
                        s_ln = raw_ln.strip()
                        if s_ln.startswith("|") and not s_ln.endswith("|"):
                            errors.append(f"{ctx}: Split Markdown table row: '{s_ln[:80]}'")

                    # 2. Zero broken table pipes or empty tbody in rendered HTML
                    if "<tbody></tbody>" in body:
                        errors.append(f"{ctx}: Rendered table has empty <tbody></tbody>")
                    for h_ln in body.splitlines():
                        if re.search(r"(?:^|>)\s*\|[^<]*\|", h_ln):
                            errors.append(f"{ctx}: Raw table pipe leaked into HTML: '{h_ln.strip()[:80]}'")

                    # 3. Zero raw bold/italic/checkbox markdown leaks
                    if re.search(r"\*\*[^*]+\*\*", body):
                        errors.append(f"{ctx}: Raw **bold** syntax leaked into HTML")
                    if re.search(r"-\s*\[\s*\]", body):
                        errors.append(f"{ctx}: Unrendered '- [ ]' checkbox leaked into HTML")

                    # 4. Zero orphan periods after full-width writing lines
                    if re.search(r'ws-(?:solid|dotted)-line"></div>\s*\.', body):
                        errors.append(f"{ctx}: Orphan period after writing line div")

                    # 5. Full-width writing line guarantees on Standard handouts
                    if ed_key == "student_standard_md":
                        if code in full_width_table_strategies:
                            if 'class="ws-solid-line"' not in body:
                                errors.append(f"{ctx}: Table strategy missing full-width .ws-solid-line in cells")
                            if 'class="ws-inline-blank"' in body:
                                errors.append(f"{ctx}: Table strategy still using short .ws-inline-blank instead of full-width lines")
                        if code == "read_05_compare_perspectives":
                            for req_cls in ("ws-dual-grid", "ws-dual-side-a", "ws-dual-side-b", "ws-dotted-line"):
                                if req_cls not in body:
                                    errors.append(f"{ctx}: Dual Perspectives handout missing required card class '{req_cls}'")
                        if code in full_width_open_strategies:
                            if 'class="ws-inline-blank"' in body or 'class="ws-inline-dotted"' in body:
                                errors.append(f"{ctx}: Open-ended strategy still using short inline span instead of full-width/flex line")

                    # 6. Spanish handouts must not contain hardcoded English 'Directions'
                    if lang == "es" and ed_key != "exemplar_md":
                        if re.search(r"<b>Directions\b", body):
                            errors.append(f"{ctx}: Spanish handout contains hardcoded English 'Directions'")

    if errors:
        print(f"[FAIL] All-Strategy Formatting Audit: Found {len(errors)} defects across {checked_count} checks:")
        for err in errors[:15]:
            print(f"  - {err}")
        return len(errors)

    print(f"[PASS] All-Strategy Formatting Audit: All {len(ALL_STRATEGY_TILES)} strategies passed ({checked_count} EN/ES Standard/Scaffolded/Exemplar renders).")
    return 0


def audit_zero_emojis() -> int:
    """Ensure zero emoji codepoints appear in app.py, src/, or scripts/."""
    emoji_re = re.compile(
        "["
        "\U0001F300-\U0001F9FF"
        "\U0001FA00-\U0001FAFF"
        "\u2600-\u26FF"
        "\u2700-\u27BF"
        "]+"
    )
    errors = []
    py_files = [Path("app.py")] + sorted(Path("src").rglob("*.py")) + sorted(Path("scripts").rglob("*.py"))
    for p in py_files:
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        for idx, line in enumerate(text.splitlines(), 1):
            if emoji_re.search(line):
                errors.append(f"{p.as_posix()}:{idx} contains emoji character")
    if errors:
        print(f"[FAIL] Zero-Emoji Audit: Found {len(errors)} emoji occurrences:")
        for err in errors[:10]:
            print(f"  - {err}")
        return len(errors)
    print(f"[PASS] Zero-Emoji Audit: Checked {len(py_files)} Python files (0 emojis).")
    return 0


def main():
    print("=" * 60)
    print("Curriculum Product Quality & Content Audit")
    print("=" * 60)

    total_failures = 0
    total_failures += audit_catalog_vocab_completeness("output/catalog.json", min_def_len=5)
    total_failures += audit_catalog_vocab_completeness("output/spanish/catalog.json", min_def_len=10)
    total_failures += audit_vocab_index_completeness()
    total_failures += audit_vocabulary_practice_generation()
    total_failures += audit_twr_because_but_so_strategy()
    total_failures += audit_all_strategies_formatting()
    total_failures += audit_zero_emojis()

    print("=" * 60)
    if total_failures == 0:
        print("ALL QUALITY AUDIT CHECKS PASSED (100% HEALTHY)")
        sys.exit(0)
    else:
        print(f"AUDIT FAILED WITH {total_failures} DEFECT(S)")
        sys.exit(1)


if __name__ == "__main__":
    main()
