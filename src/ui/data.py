"""Cached catalog/markdown loaders, lazy PDF compilation wrappers, and DOI metadata."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

from src.exporters.pdf_exporter import compile_both_pdfs, html_to_pdf_bytes

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


@st.cache_data(show_spinner=False)
def load_catalog(mtime: float = 0.0) -> List[Dict[str, Any]]:
    cat_path = PROJECT_ROOT / "output" / "catalog.json"
    if not cat_path.exists():
        return []
    return json.loads(cat_path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def read_section_markdown_cached(path_str: str, mtime: float = 0.0) -> str:
    if not path_str:
        return ""
    p = Path(path_str)
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8")


def resolve_file_path(path_str: Optional[str]) -> Path:
    """Safely resolves file paths across Windows and Linux (Streamlit Cloud)."""
    if not path_str:
        return Path("")
    clean = str(path_str).replace("\\", "/")
    p = Path(clean)
    if p.exists():
        return p
    root_p = PROJECT_ROOT / clean
    if root_p.exists():
        return root_p
    return p


def load_section_markdown(section_meta: Dict[str, Any]) -> str:
    md_p = resolve_file_path(section_meta.get("md_file"))
    if not md_p or not md_p.exists():
        return ""
    return read_section_markdown_cached(str(md_p), md_p.stat().st_mtime)


@st.cache_data(show_spinner=False)
def compile_pdf_cached(html_content: str, title: str) -> bytes:
    """Caches compiled vector PDF bytes by HTML content hash."""
    return html_to_pdf_bytes(html_content, title=title)


@st.cache_data(show_spinner=False)
def compile_both_pdfs_cached(html1: str, title1: str, html2: str, title2: str) -> Tuple[bytes, bytes]:
    """Caches compiled vector PDF bytes for student and teacher answer key."""
    return compile_both_pdfs(html1, title1, html2, title2)


def build_chapters_map(catalog: List[Dict[str, Any]]) -> Tuple[Dict[int, Dict[str, Any]], List[int]]:
    chapters_map: Dict[int, Dict[str, Any]] = {}
    for item in catalog:
        cnum = item["chapter_num"]
        if cnum not in chapters_map:
            chapters_map[cnum] = {
                "chapter_num": cnum,
                "chapter_title": item["chapter_title"],
                "unit_num": item["unit_num"],
                "unit_title": item["unit_title"],
                "sections": [],
            }
        chapters_map[cnum]["sections"].append(item)
    return chapters_map, sorted(chapters_map.keys())


DOI_PARAGRAPH_OPTIONS = [
    (1, "¶1: Preamble", "When in the Course of human events, it becomes necessary for one people to dissolve..."),
    (2, "¶2: Natural Rights & Social Contract", "We hold these truths to be self-evident, that all men are created equal..."),
    (3, "¶3: Grievance 1 (Assent to Laws)", "He has refused his Assent to Laws, the most wholesome and necessary for the public good."),
    (4, "¶4: Grievance 2 (Suspension of Laws)", "He has forbidden his Governors to pass Laws of immediate and pressing importance..."),
    (5, "¶5: Grievance 3 (Relinquishing Representation)", "He has refused to pass other Laws for the accommodation of large districts of people..."),
    (6, "¶6: Grievance 4 (Unusual Meeting Places)", "He has called together legislative bodies at places unusual, uncomfortable, and distant..."),
    (7, "¶7: Grievance 5 (Dissolving Representative Houses)", "He has dissolved Representative Houses repeatedly, for opposing with manly firmness..."),
    (8, "¶8: Grievance 6 (Refusing New Elections)", "He has refused for a long time, after such dissolutions, to cause others to be elected..."),
    (9, "¶9: Grievance 7 (Obstructing Population)", "He has endeavoured to prevent the population of these States; obstructing Naturalization..."),
    (10, "¶10: Grievance 8 (Obstructing Judiciary)", "He has obstructed the Administration of Justice, by refusing Assent to Judiciary Laws..."),
    (11, "¶11: Grievance 9 (Judges Dependent on King)", "He has made Judges dependent on his Will alone, for the tenure of their offices..."),
    (12, "¶12: Grievance 10 (Swarms of Officers)", "He has erected a multitude of New Offices, and sent hither swarms of Officers to harrass..."),
    (13, "¶13: Grievance 11 (Peacetime Standing Armies)", "He has kept among us, in times of peace, Standing Armies without the Consent of legislatures..."),
    (14, "¶14: Grievance 12 (Military Superior to Civil)", "He has affected to render the Military independent of and superior to the Civil power..."),
    (15, "¶15: Grievance 13 (Foreign Jurisdiction)", "He has combined with others to subject us to a jurisdiction foreign to our constitution..."),
    (16, "¶16: Grievance 14 (Quartering Armed Troops)", "For Quartering large bodies of armed troops among us..."),
    (17, "¶17: Grievance 15 (Mock Trials for Murder)", "For protecting them, by a mock Trial, from punishment for any Murders they commit..."),
    (18, "¶18: Grievance 16 (Cutting Off Global Trade)", "For cutting off our Trade with all parts of the world..."),
    (19, "¶19: Grievance 17 (Taxes Without Consent)", "For imposing Taxes on us without our Consent..."),
    (20, "¶20: Grievance 18 (Depriving Trial by Jury)", "For depriving us in many cases, of the benefits of Trial by Jury..."),
    (21, "¶21: Grievance 19 (Transporting Across Seas)", "For transporting us beyond Seas to be tried for pretended offences..."),
    (22, "¶22: Grievance 20 (Abolishing English Laws)", "For abolishing the free System of English Laws in a neighboring Province..."),
    (23, "¶23: Grievance 21 (Taking Away Charters)", "For taking away our Charters, abolishing our most valuable Laws, and altering Governments..."),
    (24, "¶24: Grievance 22 (Suspending Legislatures)", "For suspending our own Legislatures, and declaring themselves invested with power..."),
    (25, "¶25: Grievance 23 (Abdication & Waging War)", "He has abdicated Government here, by declaring us out of his Protection and Waging War..."),
    (26, "¶26: Grievance 24 (Plundering Seas & Towns)", "He has plundered our seas, ravaged our Coasts, burnt our towns, and destroyed lives..."),
    (27, "¶27: Grievance 25 (Foreign Mercenaries)", "He is transporting large Armies of foreign Mercenaries to complete works of death & tyranny..."),
    (28, "¶28: Grievance 26 (Captive Citizens at Sea)", "He has constrained our fellow Citizens taken Captive on high Seas to bear Arms against Country..."),
    (29, "¶29: Grievance 27 (Domestic Insurrections)", "He has excited domestic insurrections amongst us, and endeavored to bring on frontier warfare..."),
    (30, "¶30: Petitions for Redress", "In every stage of these Oppressions We have Petitioned for Redress in most humble terms..."),
    (31, "¶31: Appeal to British Brethren", "Nor have We been wanting in attentions to our British brethren. We have warned them..."),
    (32, "¶32: Resolution of Independence", "We, therefore, solemnly declare, That these United Colonies are Free and Independent States..."),
]
