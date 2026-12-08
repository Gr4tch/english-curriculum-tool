"""
8th Grade U.S. History (English) — Curriculum Design Studio
National Geographic: American Stories (Beginnings to 1877)

Slim application router dispatching:
  - Home Gateway (`src/ui/views/home.py`)
  - Modular Curriculum Packet Builder (`src/ui/views/packet_builder.py`)
  - Packet Review & Lazy PDF/Drive Export (`src/ui/views/packet_export.py`)
  - Standalone Strategy Worksheet Gallery (`src/ui/views/gallery.py`)
"""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

from src.strategy_bank import CHAPTER_STANDARDS_MAP
from src.ui.auth import verify_access
from src.ui.data import build_chapters_map, load_catalog
from src.ui.state import apply_pending_draft_sync, init_navigation_and_query_params
from src.ui.styles import inject_studio_styles
from src.ui.views.gallery import render_gallery_view
from src.ui.views.home import render_home_view
from src.ui.views.packet_builder import render_packet_builder_view
from src.ui.views.packet_export import render_packet_export_view

st.set_page_config(
    page_title="8th Grade U.S. History Curriculum Studio",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_studio_styles()

# Load GEMINI_API_KEY if present in Streamlit secrets (non-blocking)
try:
    if "GEMINI_API_KEY" in st.secrets and not os.environ.get("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

if not verify_access():
    st.stop()

cat_path = Path(__file__).resolve().parent / "output" / "catalog.json"
cat_mtime = cat_path.stat().st_mtime if cat_path.exists() else 0.0
catalog = load_catalog(cat_mtime)

if not catalog:
    st.error("Textbook catalog (`output/catalog.json`) not found. Please run the compiler first.")
    st.stop()

chapters_map, sorted_chapter_nums = build_chapters_map(catalog)
init_navigation_and_query_params(chapters_map, sorted_chapter_nums)
apply_pending_draft_sync()

selected_ch_num = st.session_state["selected_ch_num"]
if selected_ch_num not in chapters_map:
    selected_ch_num = 5 if 5 in chapters_map else sorted_chapter_nums[0]
    st.session_state["selected_ch_num"] = selected_ch_num

ch_info = chapters_map[selected_ch_num]
ch_sections = ch_info["sections"]
ch_std_info = CHAPTER_STANDARDS_MAP.get(str(selected_ch_num), CHAPTER_STANDARDS_MAP.get("5", {}))
raw_unit = str(ch_info["unit_title"])
display_unit = raw_unit if raw_unit.lower().startswith("unit") else f"Unit {ch_info['unit_num']}: {raw_unit}"
eq_text = ch_std_info.get("essential_question", "")

nav_view = st.session_state["nav_view"]
if nav_view == "home":
    render_home_view(
        chapters_map=chapters_map,
        sorted_chapter_nums=sorted_chapter_nums,
        selected_ch_num=selected_ch_num,
        ch_info=ch_info,
        ch_sections=ch_sections,
        display_unit=display_unit,
        eq_text=eq_text,
    )
elif nav_view == "packet":
    render_packet_builder_view(
        chapters_map=chapters_map,
        sorted_chapter_nums=sorted_chapter_nums,
        selected_ch_num=selected_ch_num,
        ch_sections=ch_sections,
        display_unit=display_unit,
        eq_text=eq_text,
    )
elif nav_view == "packet_export":
    render_packet_export_view(
        selected_ch_num=selected_ch_num,
        display_unit=display_unit,
        eq_text=eq_text,
    )
elif nav_view == "gallery":
    render_gallery_view(
        chapters_map=chapters_map,
        sorted_chapter_nums=sorted_chapter_nums,
        selected_ch_num=selected_ch_num,
        display_unit=display_unit,
        eq_text=eq_text,
    )
