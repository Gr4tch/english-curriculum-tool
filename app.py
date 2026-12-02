"""
8th Grade U.S. History (English) — Curriculum Design Studio
National Geographic: American Stories (Beginnings to 1877)

Features a 2-Path Guided Wizard:
  1. Modular Curriculum Packet Builder (Dynamic Horizontal Page Tray, Scope Chooser, Presets, Cover & Footer options)
  2. Standalone Strategy Worksheet Gallery (All-in-One Visual Thumbnail Grid across 18 strategies, Side-by-Side Review)

Exports directly to 100% Vector Print-Ready PDFs (Letter size) and synchronized Google Drive folders.
# Updated with clean TWR clauses and robust multi-section sequencing.
"""

import json
import logging
import importlib
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

import streamlit as st

import src.strategy_bank
import src.packet_builder
import src.preview_renderer

# Auto-reload submodules so Streamlit Cloud workers never retain stale function signatures
try:
    importlib.reload(src.strategy_bank)
    importlib.reload(src.packet_builder)
    importlib.reload(src.preview_renderer)
except Exception:
    pass

from src.strategy_bank import (
    CENTRAL_IDEA_STRATEGIES,
    PRINTED_MAIN_IDEA_MODES,
    READING_ORGANIZERS,
    CRITICAL_THINKING_STRATEGIES,
    VOCAB_MODES,
    READING_MODES,
    COVER_PAGE_MODES,
    GRADE_BOX_MODES,
    OPTIONAL_TWR_STRATEGIES,
    CHAPTER_STANDARDS_MAP,
    get_strategy_by_code,
)
from src.blueprint_designer import (
    load_all_blueprints,
    get_chapter_blueprint,
    save_chapter_blueprint,
    recommend_section_strategies,
)
from src.packet_builder import (
    generate_section_packet,
    build_standalone_strategy_handout,
    build_multi_section_strategy_handout,
    build_chapter_student_booklet,
    build_chapter_master_teacher_plan,
    build_chapter_review_and_assessment,
    build_custom_modular_packet,
    group_sections_by_major,
    get_page_blocks,
    estimate_subsection_block_units,
    estimate_page_fill_pct,
    auto_pack_major_section_spread,
    build_major_section_spread_pages,
    build_packed_page_content,
)
from src.packet_storage import (
    serialize_packet_draft,
    deserialize_packet_draft,
    save_packet_draft,
    list_saved_packet_drafts,
    load_packet_draft,
    delete_packet_draft,
    format_saved_timestamp,
    generate_draft_id,
)
from src.strategy_thumbnails import (
    ALL_STRATEGY_TILES,
    get_tile_by_code,
)
from pdf_exporter import (
    html_to_pdf_bytes,
    compile_both_pdfs,
    create_pdf_bundle_zip,
    upload_pdf_to_google_drive,
    upload_packet_bundle_to_google_drive,
    get_target_multi_section_folder,
    get_target_custom_units_folder,
)
from doc_exporter import (
    ROOT_FOLDER_NAME,
    TEMP_DOCS_DIR,
    get_gdrive_service,
    get_target_chapter_folder,
    get_target_section_folder,
    grant_file_permissions,
    build_docx_file,
    get_docx_bytes,
)
from src.preview_renderer import (
    render_preview_handout,
    render_preview_exemplar,
    render_preview_scaffold,
    render_preview_cover,
    render_preview_footer,
    format_booklet_for_web,
    format_half_sheet_2up,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIGURATION & MODERN RESPONSIVE STYLING
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="8th Grade U.S. History Curriculum Studio",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    /* Hide Streamlit header, deploy button, toolbar, and hamburger menu */
    header,
    header[data-testid="stHeader"],
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    .stAppToolbar,
    .stAppDeployButton,
    [data-testid="stAppDeployButton"] {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }
    #MainMenu {
        visibility: hidden !important;
    }
    footer {
        visibility: hidden !important;
    }
    [data-testid="stSidebar"] {
        display: none !important;
    }
    .block-container {
        padding-top: 1.0rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: clamp(1.25rem, 3vw, 3.0rem) !important;
        padding-right: clamp(1.25rem, 3vw, 3.0rem) !important;
        max-width: 1400px !important;
        margin: 0 auto !important;
    }

    /* Compact Top Bar & Strategy Toolbar Alignment */
    div[data-testid="stHorizontalBlock"]:has(div[class*="lang_toggle"]),
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_clear_active_tile"]) {
        gap: 0.45rem !important;
        align-items: center !important;
    }

    /* Compact Top Bar Buttons & Language Radio Controls */
    div[class*="st-key-top_logout_btn"] button,
    div[class*="st-key-packet_logout_btn"] button,
    div[class*="st-key-packet_export_logout_btn"] button,
    div[class*="st-key-gal_logout_btn"] button,
    div[class*="st-key-btn_back_packet"] button,
    div[class*="st-key-btn_back_packet_export"] button,
    div[class*="st-key-btn_back_gallery"] button,
    div[class*="st-key-btn_clear_active_tile"] button {
        padding-left: 0.50rem !important;
        padding-right: 0.50rem !important;
        white-space: nowrap !important;
        min-height: 38px !important;
        height: 38px !important;
    }
    div[class*="st-key-top_logout_btn"] button p,
    div[class*="st-key-packet_logout_btn"] button p,
    div[class*="st-key-packet_export_logout_btn"] button p,
    div[class*="st-key-gal_logout_btn"] button p,
    div[class*="st-key-btn_back_packet"] button p,
    div[class*="st-key-btn_back_packet_export"] button p,
    div[class*="st-key-btn_back_gallery"] button p,
    div[class*="st-key-btn_clear_active_tile"] button p {
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-size: 0.84rem !important;
    }
    div[class*="st-key-gal_scaf_toggle"] label p,
    div[class*="st-key-gal_half_sheet_toggle"] label p {
        white-space: nowrap !important;
        font-size: 0.84rem !important;
    }
    div[class*="lang_toggle"] div[data-testid="stRadio"] div[role="radiogroup"],
    div[class*="lang_radio"] div[data-testid="stRadio"] div[role="radiogroup"] {
        flex-wrap: nowrap !important;
        gap: 0.45rem !important;
    }
    div[class*="lang_toggle"] div[data-testid="stRadio"] label[data-baseweb="radio"],
    div[class*="lang_radio"] div[data-testid="stRadio"] label[data-baseweb="radio"] {
        margin-right: 0 !important;
        white-space: nowrap !important;
    }
    div[class*="lang_toggle"] div[data-testid="stRadio"] p,
    div[class*="lang_radio"] div[data-testid="stRadio"] p {
        white-space: nowrap !important;
        font-size: 0.84rem !important;
    }

    /* Top Banner Styling */
    .top-thin-bar {
        background: #0f172a;
        color: white;
        padding: 0.75rem 1.25rem;
        border-radius: 10px;
        margin-bottom: 1.0rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
    }
    .top-thin-bar h2 {
        color: white !important;
        font-size: 1.25rem !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Navigation Breadcrumbs */
    .breadcrumb-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #f1f5f9;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 0.5rem 1.0rem;
        margin-bottom: 1.0rem;
    }
    .breadcrumb-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #1e3a8a;
    }

    /* Hero Pathway Cards */
    .hero-card {
        background: #ffffff;
        border: 1.5px solid #e2e8f0;
        border-radius: 14px;
        padding: 2.2rem 2.0rem 2.0rem 2.0rem;
        min-height: 200px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        text-decoration: none !important;
        color: inherit !important;
        box-shadow: 0 4px 12px -2px rgba(15, 23, 42, 0.06);
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.22s ease;
        margin-bottom: 0.75rem;
    }
    .hero-blue {
        border-top: 6px solid #2563eb !important;
        background: linear-gradient(180deg, #eff6ff 0%, #ffffff 48%);
    }
    .hero-indigo {
        border-top: 6px solid #6366f1 !important;
        background: linear-gradient(180deg, #eef2ff 0%, #ffffff 48%);
    }
    .hero-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.75rem;
        line-height: 1.25;
        display: block;
    }
    .hero-desc {
        font-size: 1.05rem;
        color: #334155;
        line-height: 1.6;
        margin-bottom: 0;
        display: block;
    }

    /* Horizontal Page Tray Styling */
    .tray-container {
        background: #f8fafc;
        border: 1.5px solid #cbd5e1;
        border-radius: 10px;
        padding: 0.85rem 1.0rem;
        margin-bottom: 1.25rem;
    }
    .tray-header {
        font-size: 0.85rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #475569;
        margin-bottom: 0.65rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .page-chip-box {
        background: #ffffff;
        border: 2px solid #cbd5e1;
        border-radius: 8px;
        padding: 0.6rem 0.75rem;
        text-align: center;
        min-height: 68px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        cursor: pointer;
        transition: all 0.15s ease;
    }
    .page-chip-active {
        border-color: #1e3a8a !important;
        background: #eff6ff !important;
        box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.25) !important;
    }

    /* Badges & Pills */
    .badge-pill {
        display: inline-block;
        padding: 0.20rem 0.65rem;
        border-radius: 999px;
        font-size: 0.80rem;
        font-weight: 600;
        background: #dbeafe;
        color: #1e3a8a;
        margin-right: 0.35rem;
    }
    .badge-scaf {
        background: #fef3c7;
        color: #92400e;
    }
    .badge-gray {
        background: #f1f5f9;
        color: #475569;
    }

    /* Visual Strategy Grid Cards */
    .visual-grid-card {
        background: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-radius: 10px;
        padding: 0.75rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
        transition: all 0.15s ease;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 245px;
    }
    .visual-grid-card:hover {
        border-color: #3b82f6;
        box-shadow: 0 4px 10px rgba(59, 130, 246, 0.15);
        transform: translateY(-2px);
    }
    .visual-grid-card-selected {
        border: 2px solid #1e3a8a !important;
        background: #f0f7ff !important;
        box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.3) !important;
    }

    /* Action Buttons (Strictly zero emojis) */
    div.stDownloadButton > button:not([kind="primary"]),
    div.stDownloadButton > button:first-child:not([kind="primary"]) {
        background-color: #f8fafc !important;
        color: #1e3a8a !important;
        border: 2px solid #1e3a8a !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        font-size: 0.85rem !important;
        padding: 0.55rem 0.65rem !important;
        white-space: nowrap !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.08) !important;
        transition: all 0.15s ease-in-out !important;
        cursor: pointer !important;
    }
    div.stDownloadButton > button p {
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-size: 0.85rem !important;
    }
    div.stDownloadButton > button:not([kind="primary"]):hover {
        background-color: #1e3a8a !important;
        color: #ffffff !important;
        box-shadow: 0 4px 8px rgba(30, 58, 138, 0.22) !important;
        transform: translateY(-1px) !important;
    }
    div.stDownloadButton > button:not([kind="primary"]):hover p {
        color: #ffffff !important;
    }

    div.stDownloadButton > button[kind="primary"],
    div.stDownloadButton > button[data-testid="baseButton-primary"],
    div.stDownloadButton > button[data-testid="stBaseButton-primary"] {
        background-color: #1e3a8a !important;
        color: #ffffff !important;
        border: 2px solid #172554 !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        font-size: 0.85rem !important;
        padding: 0.55rem 0.65rem !important;
        white-space: nowrap !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.2) !important;
        transition: all 0.15s ease-in-out !important;
        cursor: pointer !important;
    }
    div.stDownloadButton > button[kind="primary"]:hover {
        background-color: #172554 !important;
        border-color: #0f172a !important;
        color: #ffffff !important;
        box-shadow: 0 4px 8px rgba(30, 58, 138, 0.38) !important;
        transform: translateY(-1px) !important;
    }

    /* Google Drive Action Buttons */
    button[aria-label*="Google Drive"],
    button[aria-label*="google drive"],
    .gdrive-action-btn button {
        background-color: #1e40af !important;
        color: #ffffff !important;
        border: 1.5px solid #1d4ed8 !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        font-size: 0.90rem !important;
        padding: 0.6rem 1rem !important;
        box-shadow: 0 2px 4px rgba(30, 64, 175, 0.2) !important;
        transition: all 0.15s ease-in-out !important;
        cursor: pointer !important;
    }
    button[aria-label*="Google Drive"]:hover,
    button[aria-label*="google drive"]:hover,
    .gdrive-action-btn button:hover {
        background-color: #1e3a8a !important;
        border-color: #172554 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 8px rgba(30, 64, 175, 0.35) !important;
        transform: translateY(-1px) !important;
    }

    /* General Primary Action Buttons */
    div.stButton > button[kind="primary"]:not([aria-label*="Google Drive"]),
    div.stButton > button[data-testid="baseButton-primary"]:not([aria-label*="Google Drive"]),
    div.stButton > button[data-testid="stBaseButton-primary"]:not([aria-label*="Google Drive"]),
    button[kind="primary"]:not([aria-label*="Google Drive"]) {
        background-color: #1e3a8a !important;
        color: #ffffff !important;
        border: 2px solid #172554 !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        font-size: 0.90rem !important;
        padding: 0.6rem 1rem !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.2) !important;
        transition: all 0.15s ease-in-out !important;
        cursor: pointer !important;
    }
    div.stButton > button[kind="primary"]:not([aria-label*="Google Drive"]):hover,
    button[kind="primary"]:not([aria-label*="Google Drive"]):hover {
        background-color: #172554 !important;
        border-color: #0f172a !important;
        color: #ffffff !important;
        box-shadow: 0 4px 8px rgba(30, 58, 138, 0.35) !important;
        transform: translateY(-1px) !important;
    }

    /* Expanders */
    div[data-testid="stExpander"] {
        border: 1.5px solid #cbd5e1 !important;
        border-radius: 8px !important;
        background-color: #ffffff !important;
        color: #0f172a !important;
        margin-bottom: 0.85rem !important;
    }
    div[data-testid="stExpander"] details summary {
        font-weight: 700 !important;
        color: #0f172a !important;
        font-size: 0.94rem !important;
        padding: 0.65rem 0.85rem !important;
        background-color: #f8fafc !important;
    }
    div[data-testid="stExpander"] div[data-testid="stExpanderDetails"] {
        background-color: #ffffff !important;
        padding: 1rem !important;
    }
    div[data-testid="stExpander"] p,
    div[data-testid="stExpander"] span,
    div[data-testid="stExpander"] label,
    div[data-testid="stExpander"] li {
        color: #1e293b !important;
    }

    /* Selectbox Dropdowns: Visible Border & Contrast */
    div[data-testid="stSelectbox"] div[role="group"],
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        border: 1.5px solid #94a3b8 !important;
        border-radius: 8px !important;
        background-color: #ffffff !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
        transition: all 0.15s ease-in-out !important;
    }
    div[data-testid="stSelectbox"] div[role="group"]:hover,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover {
        border-color: #1e3a8a !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.12) !important;
    }
    div[data-testid="stSelectbox"] div[role="group"]:focus-within,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {
        border-color: #1e3a8a !important;
        box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.20) !important;
    }

    /* Popover Buttons: Consistent 38px Navbar Height & Clean Borders */
    div[data-testid="stPopover"] > button {
        border: 1.5px solid #94a3b8 !important;
        border-radius: 8px !important;
        background-color: #ffffff !important;
        color: #1e293b !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        height: 38px !important;
        min-height: 38px !important;
        max-height: 38px !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
        transition: all 0.15s ease-in-out !important;
        white-space: nowrap !important;
        padding: 0 6px !important;
        overflow: hidden !important;
    }
    div[data-testid="stPopover"] > button:hover {
        border-color: #1e3a8a !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.12) !important;
        color: #1e3a8a !important;
    }
    div[data-testid="stPopover"] > button p {
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        margin: 0 !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
    }
    div[data-testid="stPopoverBody"] {
        padding: 1rem !important;
        max-width: 460px !important;
    }
    div[data-testid="stPopoverBody"] div[data-testid="stCheckbox"] {
        padding: 0.30rem 0.50rem !important;
        border-radius: 6px !important;
        transition: background-color 0.15s ease !important;
    }
    div[data-testid="stPopoverBody"] div[data-testid="stCheckbox"]:hover {
        background-color: #f1f5f9 !important;
    }

    /* MultiSelect Styling: Modern Soft Pill Chips */
    div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
        border: 1.5px solid #94a3b8 !important;
        border-radius: 8px !important;
        background-color: #ffffff !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
    }
    div[data-testid="stMultiSelect"] div[data-baseweb="tag"] {
        background-color: #eff6ff !important;
        border: 1px solid #bfdbfe !important;
        border-radius: 6px !important;
        color: #1e40af !important;
        font-weight: 600 !important;
        font-size: 0.80rem !important;
        padding: 2px 6px !important;
    }
    div[data-testid="stMultiSelect"] div[data-baseweb="tag"] span {
        color: #1e40af !important;
    }
    div[data-testid="stMultiSelect"] div[data-baseweb="tag"] svg {
        fill: #1e40af !important;
    }

    /* Strategy Gallery Tiles: Interactive Card & Hover Zoom */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]) {
        position: relative !important;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
        cursor: pointer !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]):hover {
        transform: translateY(-4px) scale(1.025) !important;
        z-index: 20 !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]) div.strategy-tile-card {
        transition: border-color 0.22s ease, box-shadow 0.22s ease !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]):hover div.strategy-tile-card {
        border-color: #1e3a8a !important;
        box-shadow: 0 12px 28px -4px rgba(30, 58, 138, 0.16), 0 6px 12px -4px rgba(15, 23, 42, 0.08) !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]):active {
        transform: translateY(-1px) scale(0.99) !important;
    }

    .pkt-tile-thumb {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 0.3rem;
        height: 84px;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
    }
    .pkt-tile-thumb svg {
        max-height: 74px !important;
        max-width: 100% !important;
        width: auto !important;
        height: auto !important;
    }

    /* Full Tile Invisible Button Overlay */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]) div[class*="st-key-btn_tile_"],
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]) div[class*="st-key-btn_hero_"] {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        z-index: 10 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]) div[class*="st-key-btn_tile_"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tile_"]) div[class*="st-key-btn_tile_"] div.stButton button,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]) div[class*="st-key-btn_hero_"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]) div[class*="st-key-btn_hero_"] div.stButton button {
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        cursor: pointer !important;
        border: none !important;
        background: transparent !important;
        padding: 0 !important;
        margin: 0 !important;
        box-shadow: none !important;
    }

    /* Hero Pathway Cards Column Hover */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]) {
        position: relative !important;
        cursor: pointer !important;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]):hover {
        transform: translateY(-4px) scale(1.015) !important;
        z-index: 10 !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]):hover .hero-card {
        box-shadow: 0 16px 32px -4px rgba(15, 23, 42, 0.12), 0 6px 12px -4px rgba(15, 23, 42, 0.06) !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]):hover .hero-blue {
        border-color: #93c5fd !important;
        border-top: 6px solid #1d4ed8 !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_hero_"]):hover .hero-indigo {
        border-color: #c7d2fe !important;
        border-top: 6px solid #4f46e5 !important;
    }

    /* Dynamic Page Tray Horizontal Scrolling Container */
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_tray_tile_"]) {
        overflow-x: auto !important;
        overflow-y: hidden !important;
        flex-wrap: nowrap !important;
        display: flex !important;
        align-items: stretch !important;
        gap: 14px !important;
        padding: 0.6rem 0.4rem 1.1rem 0.4rem !important;
        scrollbar-width: thin !important;
        scrollbar-color: #3b82f6 #f1f5f9 !important;
        -webkit-overflow-scrolling: touch !important;
    }

    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_tray_tile_"])::-webkit-scrollbar {
        height: 10px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_tray_tile_"])::-webkit-scrollbar-track {
        background: #f1f5f9 !important;
        border-radius: 6px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_tray_tile_"])::-webkit-scrollbar-thumb {
        background: #cbd5e1 !important;
        border-radius: 6px !important;
        border: 2px solid #f1f5f9 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_tray_tile_"])::-webkit-scrollbar-thumb:hover {
        background: #1e3a8a !important;
    }

    /* Fixed Card Dimensions for Tray Tiles (Prevents Squishing on Many Pages) */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]),
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]) {
        flex: 0 0 185px !important;
        min-width: 185px !important;
        max-width: 185px !important;
        width: 185px !important;
        position: relative !important;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
        cursor: pointer !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]):hover,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]):hover {
        transform: translateY(-4px) scale(1.025) !important;
        z-index: 15 !important;
    }

    .tray-preview-card {
        transition: border-color 0.22s ease, box-shadow 0.22s ease !important;
        border-radius: 10px;
        padding: 0.75rem;
        min-height: 220px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        margin-bottom: 0.5rem;
        position: relative;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]):hover .tray-preview-card {
        border-color: #1e3a8a !important;
        box-shadow: 0 12px 28px -4px rgba(30, 58, 138, 0.16), 0 6px 12px -4px rgba(15, 23, 42, 0.08) !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]):active .tray-preview-card,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]):active .tray-add-card {
        transform: translateY(-1px) scale(0.99) !important;
    }

    /* Invisible overlay button that turns the whole tile into a button */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]) div[class*="st-key-btn_tray_tile_"],
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]) div[class*="st-key-btn_add_tray_page"] {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        z-index: 10 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]) div[class*="st-key-btn_tray_tile_"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]) div[class*="st-key-btn_tray_tile_"] div.stButton button,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]) div[class*="st-key-btn_add_tray_page"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]) div[class*="st-key-btn_add_tray_page"] div.stButton button {
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        cursor: pointer !important;
        border: none !important;
        background: transparent !important;
        padding: 0 !important;
        margin: 0 !important;
        box-shadow: none !important;
    }

    /* Small, visible 'X' Delete Button on the Tile */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_del_"]) div[class*="st-key-btn_tray_del_"] {
        position: absolute !important;
        top: 8px !important;
        right: 10px !important;
        z-index: 25 !important;
        width: 24px !important;
        height: 24px !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_del_"]) div[class*="st-key-btn_tray_del_"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_del_"]) div[class*="st-key-btn_tray_del_"] div.stButton button {
        width: 24px !important;
        height: 24px !important;
        min-height: 24px !important;
        max-height: 24px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        margin: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 0.70rem !important;
        font-weight: 700 !important;
        line-height: 1 !important;
        background: #f1f5f9 !important;
        border: 1px solid #cbd5e1 !important;
        color: #64748b !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.08) !important;
        cursor: pointer !important;
        transition: all 0.15s ease !important;
        opacity: 1 !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_del_"]) div[class*="st-key-btn_tray_del_"] div.stButton button:hover {
        background: #fee2e2 !important;
        border-color: #ef4444 !important;
        color: #b91c1c !important;
        transform: scale(1.15) !important;
    }

    .tray-sheet-mockup {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 0.45rem;
        height: 110px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        margin: 0.35rem 0;
        transition: transform 0.2s ease, box-shadow 0.2s ease !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_tray_tile_"]):hover .tray-sheet-mockup {
        transform: scale(1.03) !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08) !important;
    }

    .tray-add-card {
        border: 2px dashed #94a3b8;
        background: #f8fafc;
        border-radius: 10px;
        padding: 0.75rem;
        min-height: 220px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        margin-bottom: 0.5rem;
        transition: all 0.22s ease !important;
    }

    div[data-testid="stColumn"]:has(div[class*="st-key-btn_add_tray_page"]):hover .tray-add-card {
        border-color: #1e3a8a !important;
        background: #eff6ff !important;
    }

    /* ── Horizontal Page Inspector Navigation ── */
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_insp_page_"]) {
        overflow-x: auto !important;
        overflow-y: hidden !important;
        flex-wrap: nowrap !important;
        display: flex !important;
        align-items: stretch !important;
        gap: 10px !important;
        padding: 0.35rem 0.25rem 0.75rem 0.25rem !important;
        width: 100% !important;
        max-width: 100% !important;
        box-sizing: border-box !important;
        scrollbar-width: thin !important;
        scrollbar-color: #3b82f6 #f1f5f9 !important;
        -webkit-overflow-scrolling: touch !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_insp_page_"])::-webkit-scrollbar {
        height: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_insp_page_"])::-webkit-scrollbar-track {
        background: #f1f5f9 !important;
        border-radius: 6px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_insp_page_"])::-webkit-scrollbar-thumb {
        background: #cbd5e1 !important;
        border-radius: 6px !important;
        border: 1px solid #f1f5f9 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-btn_insp_page_"])::-webkit-scrollbar-thumb:hover {
        background: #1e3a8a !important;
    }

    .inspector-tile {
        border-radius: 8px;
        padding: 0.5rem 0.65rem;
        cursor: pointer;
        transition: all 0.18s ease;
        text-align: center;
        height: 76px;
        width: 100%;
        box-sizing: border-box;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        margin-bottom: 0.2rem;
    }
    .inspector-tile-active {
        border: 2.5px solid #1e3a8a !important;
        background: #eff6ff !important;
        box-shadow: 0 4px 12px rgba(30, 58, 138, 0.12) !important;
    }
    .inspector-tile-inactive {
        border: 1.5px solid #cbd5e1 !important;
        background: #ffffff !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_insp_page_"]):hover .inspector-tile-inactive {
        border-color: #1e3a8a !important;
        background: #f8fafc !important;
        transform: translateY(-2px);
    }

    /* Fixed-width inspector tile columns with invisible overlay button */
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_insp_page_"]) {
        flex: 0 0 158px !important;
        min-width: 158px !important;
        max-width: 158px !important;
        width: 158px !important;
        position: relative !important;
        cursor: pointer !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_insp_page_"]) div[class*="st-key-btn_insp_page_"] {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: 100% !important;
        z-index: 10 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_insp_page_"]) div[class*="st-key-btn_insp_page_"] div.stButton,
    div[data-testid="stColumn"]:has(div[class*="st-key-btn_insp_page_"]) div[class*="st-key-btn_insp_page_"] div.stButton button {
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        cursor: pointer !important;
        border: none !important;
        background: transparent !important;
        padding: 0 !important;
        margin: 0 !important;
        box-shadow: none !important;
    }

    /* Prev/Next controls bar for Page Inspector */
    div[class*="st-key-btn_prev_page"] div.stButton button,
    div[class*="st-key-btn_next_page"] div.stButton button {
        height: 38px !important;
        min-height: 38px !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        background: #f1f5f9 !important;
        border: 1.5px solid #cbd5e1 !important;
        color: #1e293b !important;
        white-space: nowrap !important;
    }
    div[class*="st-key-btn_prev_page"] div.stButton button:hover,
    div[class*="st-key-btn_next_page"] div.stButton button:hover {
        background: #e2e8f0 !important;
        border-color: #1e3a8a !important;
        color: #1e3a8a !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────────────────────────────────────
# DATA LOADERS & HELPERS
# ─────────────────────────────────────────────────────────────────────────────

try:
    st.cache_data.clear()
except Exception:
    pass


def load_catalog(mtime: float = 0.0) -> List[Dict[str, Any]]:
    cat_path = Path("output/catalog.json")
    if not cat_path.exists():
        return []
    return json.loads(cat_path.read_text(encoding="utf-8"))


def load_vocab_index(mtime: float = 0.0) -> Dict[str, Any]:
    vp = Path("output/vocab_index.json")
    if not vp.exists():
        return {}
    return json.loads(vp.read_text(encoding="utf-8"))


def load_chapter_reviews(mtime: float = 0.0) -> Dict[str, Any]:
    rp = Path("output/chapter_reviews.json")
    if not rp.exists():
        return {}
    return json.loads(rp.read_text(encoding="utf-8"))


def resolve_file_path(path_str: Optional[str]) -> Path:
    """Safely resolves file paths across Windows and Linux (Streamlit Cloud)."""
    if not path_str:
        return Path("")
    clean = str(path_str).replace("\\", "/")
    p = Path(clean)
    if p.exists():
        return p
    root_p = Path(__file__).resolve().parent / clean
    if root_p.exists():
        return root_p
    return p


def render_clean_html(html_str: str) -> None:
    """
    Safely renders HTML in Streamlit by collapsing inter-tag newlines and leading indentation.
    Guarantees CommonMark/Markdown never coerces indented HTML or empty conditional lines into <pre><code> blocks.
    """
    clean = re.sub(r">\s*\n\s*<", "><", html_str.strip())
    clean = re.sub(r"\n\s*", " ", clean)
    st.markdown(clean, unsafe_allow_html=True)


DOI_PARAGRAPH_OPTIONS = [
    (1, "¶1: Preamble", "When in the Course of human events, it becomes necessary for one people to dissolve..."),
    (2, "¶2: Natural Rights & Social Contract", "We hold these truths to be self-evident, that all men are created equal..."),
    (3, "¶3: Grievance 1 (Assent to Laws)", "He has refused his Assent to Laws, the most wholesome and necessary for the public good."),
    (4, "¶4: Grievance 2 (Suspension of Laws)", "He has forbidden his Governors to pass Laws of immediate and pressing importance..."),
    (5, "¶5: Grievance 3 (Relinquishing Representation)", "He has refused to pass other Laws for the accommodation of large districts of people..."),
    (6, "¶6: Grievance 4 (Unusual Meeting Places)", "He has called together legislative bodies at places unusual, uncomfortable, and distant..."),
    (7, "¶7: Grievance 5 (Dissolving Legislatures)", "He has dissolved Representative Houses repeatedly, for opposing with manly firmness..."),
    (8, "¶8: Grievance 6 (Refusing Elections)", "He has refused for a long time, after such dissolutions, to cause others to be elected..."),
    (9, "¶9: Grievance 7 (Obstructing Population & Lands)", "He has endeavored to prevent the population of these States; obstructing Naturalization..."),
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
    (25, "¶25: Grievance 23 (Abdication & Waging War)", "He has abdicated Government here, by declaring us out of his Protection and waging War..."),
    (26, "¶26: Grievance 24 (Plundering Seas & Towns)", "He has plundered our seas, ravaged our Coasts, burnt our towns, and destroyed lives..."),
    (27, "¶27: Grievance 25 (Foreign Mercenaries)", "He is transporting large Armies of foreign Mercenaries to complete works of death & tyranny..."),
    (28, "¶28: Grievance 26 (Captive Citizens at Sea)", "He has constrained our fellow Citizens taken Captive on high Seas to bear Arms against Country..."),
    (29, "¶29: Grievance 27 (Domestic Insurrections)", "He has excited domestic insurrections amongst us, and endeavored to bring on frontier warfare..."),
    (30, "¶30: Petitions for Redress", "In every stage of these Oppressions We have Petitioned for Redress in most humble terms..."),
    (31, "¶31: Appeal to British Brethren", "Nor have We been wanting in attentions to our British brethren. We have warned them..."),
    (32, "¶32: Resolution of Independence", "We, therefore, solemnly declare, That these United Colonies are Free and Independent States..."),
]

DOI_PARAGRAPH_OPTIONS_ES = [
    (1, "¶1: Preámbulo", "Cuando en el curso de los acontecimientos humanos se hace necesario para un pueblo disolver..."),
    (2, "¶2: Derechos naturales y pacto social", "Sostenemos como evidentes estas verdades: que todos los hombres son creados iguales..."),
    (3, "¶3: Agravio 1 (Asentimiento a leyes)", "Ha rehusado asentir a las leyes más convenientes y necesarias al bien público."),
    (4, "¶4: Agravio 2 (Suspensión de leyes)", "Ha prohibido a sus gobernadores aprobar aun aquellas leyes que eran de inmediata necesidad..."),
    (5, "¶5: Agravio 3 (Renuncia a la representación)", "Ha desaprobado las leyes dictadas para el reparto de distritos exigiendo renunciar a la representación..."),
    (6, "¶6: Agravio 4 (Lugares de reunión inusuales)", "Ha convocado a los cuerpos legislativos fuera de los lugares acostumbrados..."),
    (7, "¶7: Agravio 5 (Disolución de asambleas)", "Ha disuelto repetidamente las salas de representantes por oponerse con firmeza..."),
    (8, "¶8: Agravio 6 (Rechazo a nuevas elecciones)", "Ha rehusado después de tanto tiempo a que se eligiesen otros cuerpos legislativos..."),
    (9, "¶9: Agravio 7 (Freno a la población)", "Se ha esforzado en estorbar los progresos de la población y la naturalización de extranjeros..."),
    (10, "¶10: Agravio 8 (Bloqueo a la justicia)", "Ha bloqueado la administración de justicia oponiéndose a leyes de tribunales..."),
    (11, "¶11: Agravio 9 (Jueces dependientes del rey)", "Ha nombrado jueces que dependen solamente de su voluntad para sus puestos y sueldos..."),
    (12, "¶12: Agravio 10 (Multitud de oficiales)", "Ha mandado una multitud de oficiales para oprimir a nuestro pueblo y empobrecerlo..."),
    (13, "¶13: Agravio 11 (Tropas en tiempos de paz)", "Ha mantenido en tiempo de paz entre nosotros tropas armadas sin consentimiento legislativo..."),
    (14, "¶14: Agravio 12 (Poder militar superior al civil)", "Ha procurado hacer al militar independiente y superior al poder civil..."),
    (15, "¶15: Agravio 13 (Jurisdicción extranjera)", "Ha combinado con nuestros vecinos para sujetarnos a una jurisdicción extraña a nuestras leyes..."),
    (16, "¶16: Agravio 14 (Acantonamiento de tropas)", "Por instalar numerosas tropas armadas entre nosotros..."),
    (17, "¶17: Agravio 15 (Juicios simulados)", "Por protegerles, con un juicio falso, del castigo por asesinatos cometidos contra los habitantes..."),
    (18, "¶18: Agravio 16 (Bloqueo al comercio)", "Por cortar nuestro comercio con todas las partes del mundo..."),
    (19, "¶19: Agravio 17 (Impuestos sin consentimiento)", "Por imponer impuestos sin nuestro consentimiento..."),
    (20, "¶20: Agravio 18 (Privación de juicio por jurado)", "Por privarnos en muchos casos de los beneficios de un juicio por jurados..."),
    (21, "¶21: Agravio 19 (Transporte a ultramar)", "Por transportarnos más allá de los mares para ser juzgados por delitos supuestos..."),
    (22, "¶22: Agravio 20 (Abolición de leyes inglesas)", "Por abolir el libre sistema de la ley inglesa en una provincia confinante..."),
    (23, "¶23: Agravio 21 (Anulación de cartas y leyes)", "Por alterar fundamentalmente las formas de nuestros gobiernos y anular nuestras leyes..."),
    (24, "¶24: Agravio 22 (Suspensión de legislaturas)", "Por suspender nuestra propia legislatura y declararse investido del poder de legislar..."),
    (25, "¶25: Agravio 23 (Abdicación y guerra)", "Ha abdicado el derecho que tenía para gobernarnos declarándonos la guerra..."),
    (26, "¶26: Agravio 24 (Saqueo y destrucción)", "Ha saqueado nuestros mares, asolado nuestras costas y quitado la vida a nuestros conciudadanos..."),
    (27, "¶27: Agravio 25 (Mercenarios extranjeros)", "Ha transportado numerosos ejércitos de mercenarios extranjeros para completar obras de muerte..."),
    (28, "¶28: Agravio 26 (Prisioneros obligados a luchar)", "Ha compelido a nuestros conciudadanos hechos prisioneros a llevar armas contra su patria..."),
    (29, "¶29: Agravio 27 (Insurrecciones y ataques fronterizos)", "Ha promovido insurrecciones domésticas y procurado ataques en las fronteras..."),
    (30, "¶30: Petición de desagravio", "En cada etapa de estas opresiones, hemos pedido justicia en los términos más humildes..."),
    (31, "¶31: Apelación a hermanos británicos", "Tampoco hemos dejado de dirigirnos a nuestros hermanos británicos advirtiéndoles..."),
    (32, "¶32: Resolución de Independencia", "Por lo tanto, declaramos que estas Colonias Unidas son Estados Libres e Independientes..."),
]


def _render_strategy_card_grid(
    tiles_list: List[Dict[str, Any]],
    active_code: Optional[str],
    key_prefix: str,
    btn_label_selected: str = "Active Layout",
    btn_label_unselected: str = "Select This Layout",
) -> None:
    """Renders a responsive 3-column card grid where the tiles themselves are the interactive buttons with hover zoom."""
    grid_cols_per_row = 3
    for row_start in range(0, len(tiles_list), grid_cols_per_row):
        row_tiles = tiles_list[row_start : row_start + grid_cols_per_row]
        cols = st.columns(grid_cols_per_row)

        for col_idx, tile in enumerate(row_tiles):
            with cols[col_idx]:
                is_sel = (tile["code"] == active_code)
                border_style = "border: 2.5px solid #1e3a8a; background: #f0f7ff;" if is_sel else "border: 1.5px solid #cbd5e1; background: #ffffff;"
                sel_badge_html = '<span style="font-size: 0.72rem; font-weight: 700; color: #1e3a8a;">Active</span>' if is_sel else ''
                clean_thumb = re.sub(r">\s*\n\s*<", "><", re.sub(r"\n\s*", " ", tile["thumbnail_svg"].strip()))

                card_html = (
                    f'<div class="strategy-tile-card{" strategy-tile-active" if is_sel else ""}" '
                    f'style="{border_style} border-radius: 10px; padding: 0.75rem; margin-bottom: 0.85rem; min-height: 255px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">'
                    f'<div>'
                    f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">'
                    f'<span class="badge-pill" style="font-size: 0.72rem; padding: 0.15rem 0.5rem;">{tile["category"]}</span>'
                    f'{sel_badge_html}'
                    f'</div>'
                    f'<div style="font-size: 0.95rem; font-weight: 700; color: #0f172a; margin-bottom: 0.2rem;">{tile["name"]}</div>'
                    f'<div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.5rem;">{tile["subtitle"]}</div>'
                    f'<div style="margin-bottom: 0.5rem;">{clean_thumb}</div>'
                    f'</div>'
                    f'<div style="font-size: 0.76rem; color: #334155; margin-top: 0.35rem; line-height: 1.35;"><b>Target:</b> {tile["best_for"]}</div>'
                    f'</div>'
                )

                render_clean_html(card_html)

                # Invisible full-card overlay button: clicking anywhere on the tile selects that layout
                btn_acc_label = f"{tile['name']} - Active" if is_sel else f"Select {tile['name']}"
                if st.button(
                    btn_acc_label,
                    key=f"btn_tile_{key_prefix}_{tile['code']}",
                    use_container_width=True,
                ):
                    st.session_state["gal_active_tile_code"] = tile["code"]
                    st.query_params["strategy"] = tile["code"]
                    st.rerun()


TILE_CAT_TO_STRATEGY_TYPE: Dict[str, str] = {
    "Central Idea": "central_idea",
    "Anti-Copycat": "anti_copycat",
    "Active Reading": "reading_organizer",
    "The Writing Revolution": "twr",
    "Writing (TWR)": "twr",
    "Critical Thinking": "critical_thinking",
    "Vocabulary": "vocab",
    "Assessment": "assessment",
}


def _filter_strategy_tiles_by_category(category_filter: str) -> List[Dict[str, Any]]:
    """Filters ALL_STRATEGY_TILES by the selected horizontal category pill."""
    if "All" in category_filter:
        return ALL_STRATEGY_TILES
    elif "Central Idea" in category_filter:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") == "Central Idea"]
    elif "Anti-Copycat" in category_filter:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") == "Anti-Copycat"]
    elif "Active Reading" in category_filter:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") == "Active Reading"]
    elif "Critical Thinking" in category_filter:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") == "Critical Thinking"]
    elif "Writing Revolution" in category_filter:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") in ["The Writing Revolution", "Writing (TWR)"]]
    else:
        return [t for t in ALL_STRATEGY_TILES if t.get("category") in ["Vocabulary", "Assessment"]]


def _render_packet_strategy_gallery(
    tiles_list: List[Dict[str, Any]],
    active_code: Optional[str],
    page_idx: int,
    block_idx: int = 0,
    key_prefix: str = "pkt",
) -> None:
    """Renders a compact 4-column visual strategy picker grid for the Packet Builder Active Page/Block Editor."""
    grid_cols_per_row = 4
    for row_start in range(0, len(tiles_list), grid_cols_per_row):
        row_tiles = tiles_list[row_start : row_start + grid_cols_per_row]
        cols = st.columns(grid_cols_per_row)

        for col_idx, tile in enumerate(row_tiles):
            with cols[col_idx]:
                is_sel = (tile["code"] == active_code)
                border_style = (
                    "border: 2.5px solid #1e3a8a; background: #eff6ff; box-shadow: 0 4px 12px rgba(30, 58, 138, 0.14);"
                    if is_sel
                    else "border: 1.5px solid #cbd5e1; background: #ffffff; box-shadow: 0 1px 2px rgba(0,0,0,0.04);"
                )
                sel_badge_html = (
                    '<span style="font-size: 0.66rem; font-weight: 700; color: #ffffff; background: #1e3a8a; padding: 1px 7px; border-radius: 999px; white-space: nowrap;">Active</span>'
                    if is_sel
                    else ""
                )
                clean_thumb = re.sub(r">\s*\n\s*<", "><", re.sub(r"\n\s*", " ", tile["thumbnail_svg"].strip()))

                card_html = (
                    f'<div class="strategy-tile-card{" strategy-tile-active" if is_sel else ""}" '
                    f'style="{border_style} border-radius: 9px; padding: 0.55rem 0.6rem; margin-bottom: 0.6rem; min-height: 158px; display: flex; flex-direction: column; justify-content: space-between; box-sizing: border-box;">'
                    f'<div>'
                    f'<div style="display: flex; justify-content: space-between; align-items: center; gap: 0.25rem; margin-bottom: 0.3rem;">'
                    f'<span class="badge-pill" style="font-size: 0.66rem; padding: 0.1rem 0.42rem; margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 125px;">{tile["category"]}</span>'
                    f'{sel_badge_html}'
                    f'</div>'
                    f'<div style="font-size: 0.84rem; font-weight: 700; color: {"#1e3a8a" if is_sel else "#0f172a"}; margin-bottom: 0.35rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{tile["name"]}</div>'
                    f'</div>'
                    f'<div class="pkt-tile-thumb">{clean_thumb}</div>'
                    f'</div>'
                )

                render_clean_html(card_html)

                btn_acc_label = f"{tile['name']} - Selected" if is_sel else f"Select {tile['name']}"
                if st.button(
                    btn_acc_label,
                    key=f"btn_tile_{key_prefix}_{page_idx}_{block_idx}_{tile['code']}",
                    use_container_width=True,
                ):
                    if "tray_pages" in st.session_state and 0 <= page_idx < len(st.session_state["tray_pages"]):
                        target_page = st.session_state["tray_pages"][page_idx]
                        new_type = TILE_CAT_TO_STRATEGY_TYPE.get(tile["category"], "central_idea")
                        if isinstance(target_page.get("blocks"), list) and 0 <= block_idx < len(target_page["blocks"]):
                            target_page["blocks"][block_idx]["strategy_type"] = new_type
                            target_page["blocks"][block_idx]["strategy_code"] = tile["code"]
                        else:
                            target_page["strategy_type"] = new_type
                            target_page["strategy_code"] = tile["code"]
                        st.session_state.pop("cached_modular_result", None)
                    st.rerun()


_LANG_WIDGET_KEYS = (
    "home_lang_toggle",
    "packet_lang_toggle",
    "cfg_lang_radio",
    "export_lang_toggle",
    "gal_lang_toggle",
)


def _sync_handout_language(source_key: str) -> None:
    """Sync handout_language and all mounted language radio keys from a changed selector."""
    val = st.session_state.get(source_key)
    if val not in ("English", "Español"):
        return
    st.session_state["handout_language"] = "es" if val == "Español" else "en"
    st.session_state.pop("cached_modular_result", None)
    for k in _LANG_WIDGET_KEYS:
        if k != source_key and k in st.session_state:
            st.session_state[k] = val
    for k in list(st.session_state.keys()):
        if k != source_key and k.startswith("modal_lang_toggle_"):
            st.session_state[k] = val


def render_language_radio(label: str, key: str, label_visibility: str = "collapsed") -> None:
    """Render a synchronized English/Español radio selector backed by handout_language."""
    expected_label = "Español" if st.session_state.get("handout_language") == "es" else "English"
    if st.session_state.get(key) != expected_label:
        st.session_state[key] = expected_label
    st.radio(
        label,
        options=["English", "Español"],
        horizontal=True,
        key=key,
        on_change=_sync_handout_language,
        args=(key,),
        label_visibility=label_visibility,
    )


@st.dialog("Full-Size Page Preview", width="large")
def show_page_preview_modal(p_cfg: Dict[str, Any], page_num: int):
    """Renders a responsive, full-size modal dialog for inspecting an individual packed or standalone page."""
    p_blocks = get_page_blocks(p_cfg)
    cur_lang = st.session_state.get("handout_language", "en")
    foot_mode = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")
    any_scaf = any(bool(b.get("is_scaffolded", False)) for b in p_blocks)

    rendered = build_packed_page_content(
        page_cfg=p_cfg,
        footer_mode=foot_mode,
        lang=cur_lang,
    )
    page_title = rendered.get("page_title", f"Page {page_num}")
    page_sub = rendered.get("page_subtitle", "")
    side = p_cfg.get("spread_side", "")
    side_lbl = " • Left Page" if (p_cfg.get("page_mode") == "packed" and side == "left") else (" • Right Page" if (p_cfg.get("page_mode") == "packed" and side == "right") else "")

    m_hdr1, m_hdr2 = st.columns([2.0, 1.2])
    with m_hdr1:
        ed_badge = '<span class="badge-pill badge-scaf" style="font-size: 0.72rem;">Includes Scaffolded</span>' if any_scaf else '<span class="badge-pill badge-gray" style="font-size: 0.72rem;">Standard Edition</span>'
        render_clean_html(
            f"""
            <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.4rem;">
                <span class="badge-pill" style="font-size: 0.85rem; padding: 0.22rem 0.65rem; background: #dbeafe; color: #1e3a8a;">Page {page_num}: {page_title}{side_lbl}</span>
                <span style="font-size: 0.96rem; font-weight: 700; color: #0f172a;">{page_sub}</span>
                {ed_badge}
            </div>
            """
        )
    with m_hdr2:
        render_language_radio("Language", key=f"modal_lang_toggle_{page_num}", label_visibility="collapsed")

    std_html = format_booklet_for_web(rendered["student_md"])
    ex_html = format_booklet_for_web(rendered["teacher_md"])

    tab_std, tab_ex = st.tabs([
        "Student Handout Preview",
        "Teacher Answer Key & Exemplar",
    ])
    with tab_std:
        st.markdown(std_html, unsafe_allow_html=True)
    with tab_ex:
        st.markdown(ex_html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# CLOUD SECRETS & PASSCODE AUTHENTICATION GATE
# ─────────────────────────────────────────────────────────────────────────────

try:
    if "GEMINI_API_KEY" in st.secrets:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass


@st.cache_resource(show_spinner=False)
def ensure_playwright_ready():
    """Installs Playwright Chromium browser binaries on cloud startup."""
    import subprocess
    import sys
    try:
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
    except Exception as e:
        logger.info(f"Playwright cloud startup check: {e}")
    return True


ensure_playwright_ready()


@st.cache_data(show_spinner=False)
def compile_pdf_cached(html_content: str, title: str) -> bytes:
    """Caches compiled vector PDF bytes by HTML content hash to maximize performance and avoid redundant renders."""
    return html_to_pdf_bytes(html_content, title=title)


@st.cache_data(show_spinner=False)
def compile_both_pdfs_cached(html1: str, title1: str, html2: str, title2: str) -> Tuple[bytes, bytes]:
    """Caches compiled vector PDF bytes for student and teacher answer key generated in a single browser session."""
    return compile_both_pdfs(html1, title1, html2, title2)


def verify_access() -> bool:
    """Passcode protection gate for secure multi-user and cloud access."""
    if st.session_state.get("authenticated", False):
        return True

    if st.query_params.get("auth") == "ok":
        st.session_state["authenticated"] = True
        return True

    expected = "HMS8thushistory"
    try:
        if "APP_PASSCODE" in st.secrets:
            expected = str(st.secrets["APP_PASSCODE"]).strip()
    except Exception:
        pass
    if "APP_PASSCODE" in os.environ:
        expected = os.environ["APP_PASSCODE"].strip()

    st.markdown(
        """
        <div style="max-width: 520px; margin: 3.5rem auto 1.5rem auto; text-align: center; background: #ffffff; padding: 2.25rem; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 20px rgba(15, 23, 42, 0.08);">
            <div style="font-size: 1.35rem; font-weight: 700; color: #0f172a; margin-bottom: 0.5rem;">
                8th Grade U.S. History Curriculum Studio
            </div>
            <div style="font-size: 0.92rem; color: #475569; margin-bottom: 0.25rem;">
                National Geographic: American Stories (Beginnings to 1877)
            </div>
            <div style="font-size: 0.85rem; color: #64748b; margin-top: 0.75rem;">
                Enter your department access passcode to open the curriculum studio.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.form("teacher_login_form"):
            entered_code = st.text_input("Teacher Passcode", type="password", placeholder="Enter passcode...")
            login_btn = st.form_submit_button("Access Studio", use_container_width=True, type="primary")
            if login_btn:
                if entered_code and entered_code.strip() == expected:
                    st.session_state["authenticated"] = True
                    st.query_params["auth"] = "ok"
                    st.rerun()
                else:
                    st.error("Incorrect passcode. Please check your credentials.")
    return False


if not verify_access():
    st.stop()


cat_p = Path("output/catalog.json")
cat_mtime = cat_p.stat().st_mtime if cat_p.exists() else 0.0
catalog = load_catalog(cat_mtime)

vocab_p = Path("output/vocab_index.json")
vocab_mtime = vocab_p.stat().st_mtime if vocab_p.exists() else 0.0
vocab_index = load_vocab_index(vocab_mtime)

reviews_p = Path("output/chapter_reviews.json")
reviews_mtime = reviews_p.stat().st_mtime if reviews_p.exists() else 0.0
chapter_reviews = load_chapter_reviews(reviews_mtime)

if not catalog:
    st.error("Textbook catalog (`output/catalog.json`) not found. Please run the compiler first.")
    st.stop()

# Group catalog by chapter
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

sorted_chapter_nums = sorted(chapters_map.keys())

# Initialize navigation session state
if "nav_view" not in st.session_state:
    st.session_state["nav_view"] = "home"
if "selected_ch_num" not in st.session_state:
    st.session_state["selected_ch_num"] = 5 if 5 in sorted_chapter_nums else sorted_chapter_nums[0]
if "handout_language" not in st.session_state:
    st.session_state["handout_language"] = "en"

# Direct navigation via query parameters (only on initial session startup)
if "query_params_initialized" not in st.session_state:
    st.session_state["query_params_initialized"] = True

    if "nav" in st.query_params:
        target_nav = str(st.query_params["nav"]).strip().lower()
        if target_nav in ["packet", "packet_export", "gallery", "home"]:
            st.session_state["nav_view"] = target_nav

    if "lang" in st.query_params:
        target_lang = str(st.query_params["lang"]).strip().lower()
        if target_lang in ["en", "es"]:
            st.session_state["handout_language"] = target_lang

    if "strategy" in st.query_params:
        strat = str(st.query_params["strategy"]).strip()
        if strat:
            st.session_state["gal_active_tile_code"] = strat

    if "ch" in st.query_params:
        try:
            st.session_state["selected_ch_num"] = int(st.query_params["ch"])
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# 1. TOP BAR: CHAPTER SELECTOR, ESSENTIAL QUESTION & LOG OUT
# ─────────────────────────────────────────────────────────────────────────────

selected_ch_num = st.session_state["selected_ch_num"]
ch_info = chapters_map[selected_ch_num]
ch_sections = ch_info["sections"]
ch_std_info = CHAPTER_STANDARDS_MAP.get(str(selected_ch_num), CHAPTER_STANDARDS_MAP.get("5", {}))
raw_unit = str(ch_info['unit_title'])
display_unit = raw_unit if raw_unit.lower().startswith("unit") else f"Unit {ch_info['unit_num']}: {raw_unit}"
eq_text = ch_std_info.get('essential_question', '')

# Render full contextual banner & chapter selector on Home Gateway screen
if st.session_state["nav_view"] == "home":
    top_col1, tc_pill, tc_lang, tc_out = st.columns([2.20, 1.30, 1.50, 0.85])

    with top_col1:
        cur_ch = st.session_state["selected_ch_num"]
        cur_ch_idx = sorted_chapter_nums.index(cur_ch) if cur_ch in sorted_chapter_nums else 0

        def on_ch_change():
            val = st.session_state.get("top_ch_select")
            if val is not None:
                st.session_state["selected_ch_num"] = val

        st.selectbox(
            "Current Textbook Chapter:",
            options=sorted_chapter_nums,
            index=cur_ch_idx,
            format_func=lambda n: f"Chapter {n:02d}: Declaration of Independence (Primary Source Document)" if (n == 18 or "Declaration" in chapters_map[n]['chapter_title']) else f"Chapter {n:02d}: {chapters_map[n]['chapter_title']} ({len(chapters_map[n]['sections'])} spreads)",
            key="top_ch_select",
            on_change=on_ch_change,
            label_visibility="collapsed",
        )

    with tc_pill:
        top_pill_label = "<b>Primary Source:</b> Declaration of Independence (32 ¶)" if "Primary Source" in ch_info['chapter_title'] else f"<b>Chapter {selected_ch_num:02d}:</b> {len(ch_sections)} Sections"
        render_clean_html(
            f"""
            <div style="display: flex; align-items: center; justify-content: center; height: 38px; overflow: hidden;">
                <span class="badge-pill" style="font-size: 0.85rem; padding: 0.32rem 0.75rem; margin-right: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; box-sizing: border-box;">
                    {top_pill_label}
                </span>
            </div>
            """
        )
    with tc_lang:
        st.markdown("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Language</div>", unsafe_allow_html=True)
        render_language_radio("Handout Language", key="home_lang_toggle", label_visibility="collapsed")
    with tc_out:
        if st.button("Log Out", key="top_logout_btn", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

    banner_html = (
        '<div style="background: #f8fafc; border: 1px solid #e2e8f0; border-left: 5px solid #1e3a8a; border-radius: 8px; padding: 0.85rem 1.15rem; margin-bottom: 1.0rem; display: grid; grid-template-columns: 1fr auto 2fr auto 1fr; align-items: center; gap: 1.25rem;">'
        '<div style="text-align: left;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Curriculum Unit</div>'
        f'<div style="font-size: 0.95rem; font-weight: 600; color: #0f172a; line-height: 1.35;">{display_unit}</div>'
        '</div>'
        '<div style="width: 1.5px; height: 38px; background: #cbd5e1;"></div>'
        '<div style="text-align: center; padding: 0 0.5rem;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Essential Question</div>'
        f'<div style="font-size: 0.88rem; font-style: italic; color: #1e293b; line-height: 1.4;">"{eq_text}"</div>'
        '</div>'
        '<div style="width: 1.5px; height: 38px; background: #cbd5e1;"></div>'
        '<div style="text-align: right;">'
        '<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.2rem;">Google Drive Folder</div>'
        f'<div style="font-size: 0.82rem; background: #e2e8f0; padding: 0.35rem 0.75rem; border-radius: 6px; color: #0f172a; font-family: monospace; font-weight: 600; white-space: nowrap; display: inline-block;">{ROOT_FOLDER_NAME}</div>'
        '</div>'
        '</div>'
    )
    render_clean_html(banner_html)


# ─────────────────────────────────────────────────────────────────────────────
# SHARED PACKET DRAFT SAVE / LOAD HELPERS (GOOGLE DRIVE + LOCAL + JSON)
# ─────────────────────────────────────────────────────────────────────────────

def _get_saved_drafts_cached(force_refresh: bool = False) -> List[Dict[str, Any]]:
    """Loads saved packet drafts once per session (and refreshes on save/delete/refresh)."""
    if force_refresh or "saved_packet_drafts_cache" not in st.session_state:
        try:
            st.session_state["saved_packet_drafts_cache"] = list_saved_packet_drafts(include_drive=True)
        except Exception as e:
            logger.warning(f"Could not list saved packet drafts: {e}")
            st.session_state["saved_packet_drafts_cache"] = list_saved_packet_drafts(include_drive=False)
    return st.session_state.get("saved_packet_drafts_cache") or []


def _apply_hydrated_draft_to_session(hydrated: Dict[str, Any]) -> None:
    """Restores a deserialized packet draft into st.session_state and clears stale widget keys."""
    for k in list(st.session_state.keys()):
        if k.startswith("ed_page_") or k.startswith("ed_blk_"):
            del st.session_state[k]
    st.session_state.pop("cached_modular_result", None)
    st.session_state.pop("cached_pkt_key", None)

    st.session_state["selected_ch_num"] = hydrated["chapter_num"]
    st.session_state["tray_chapter_num"] = hydrated["chapter_num"]
    st.session_state["tray_pages"] = hydrated["tray_pages"]
    st.session_state["active_tray_idx"] = 0
    st.session_state["active_block_idx"] = 0
    st.session_state["pkt_scope_choice"] = hydrated["packet_scope"]
    st.session_state["selected_major_key"] = hydrated["selected_major_key"]
    st.session_state["pkt_include_cover"] = bool(hydrated["include_cover"])
    st.session_state["pkt_cover_style"] = hydrated["cover_style"]
    st.session_state["pkt_footer_style"] = hydrated["footer_style"]

    lang_code = "es" if hydrated.get("handout_language") == "es" else "en"
    st.session_state["handout_language"] = lang_code
    st.session_state["active_draft_id"] = hydrated["draft_id"]
    st.session_state["active_draft_name"] = hydrated["name"]
    st.session_state["active_draft_saved_at"] = hydrated.get("saved_at", "")
    # Defer widget key synchronization to the top of the next rerun (before widgets instantiate)
    st.session_state["_pending_draft_sync"] = True


def _save_active_packet_draft(draft_name: str, save_as_new: bool = False) -> Dict[str, Any]:
    """Serializes and saves the current Packet Builder configuration to Google Drive + local cache."""
    clean_name = (draft_name or "").strip() or f"Chapter {selected_ch_num:02d} Packet Draft"
    existing_id = st.session_state.get("active_draft_id", "")
    existing_name = st.session_state.get("active_draft_name", "")
    # Reuse existing draft_id only when updating the same named draft (not Save as Copy or renamed)
    reuse_id = existing_id if (not save_as_new and existing_id and clean_name == existing_name) else None

    draft_payload = serialize_packet_draft(
        name=clean_name,
        tray_pages=st.session_state.get("tray_pages") or [],
        chapter_num=st.session_state.get("selected_ch_num", selected_ch_num),
        packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
        selected_major_key=st.session_state.get("selected_major_key", "1"),
        handout_language=st.session_state.get("handout_language", "en"),
        include_cover=bool(st.session_state.get("pkt_include_cover", False)),
        cover_style=st.session_state.get("pkt_cover_style", "central_idea_tracker"),
        footer_style=st.session_state.get("pkt_footer_style", "gb_01_points_stamp"),
        draft_id=reuse_id,
    )
    res = save_packet_draft(draft_payload, sync_drive=True)
    st.session_state["active_draft_id"] = draft_payload["draft_id"]
    st.session_state["active_draft_name"] = draft_payload["name"]
    st.session_state["active_draft_saved_at"] = draft_payload["saved_at"]
    st.session_state["_pending_draft_name_sync"] = draft_payload["name"]
    # Refresh cached draft list so the newly saved draft appears immediately
    _get_saved_drafts_cached(force_refresh=True)
    return {**res, "draft": draft_payload}


# Apply deferred draft widget synchronization BEFORE any screen widgets are instantiated
if st.session_state.pop("_pending_draft_sync", False):
    st.session_state["packet_scope_radio"] = st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)")
    st.session_state["include_cover_toggle"] = bool(st.session_state.get("pkt_include_cover", False))
    st.session_state["cover_style_select"] = st.session_state.get("pkt_cover_style", "central_idea_tracker")
    st.session_state["footer_style_select"] = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")
    st.session_state["pkt_draft_name_input"] = st.session_state.get("active_draft_name", "")
    st.session_state["pkt_export_draft_name_input"] = st.session_state.get("active_draft_name", "")
    expected_lang_lbl = "Español" if st.session_state.get("handout_language") == "es" else "English"
    for lk in _LANG_WIDGET_KEYS:
        st.session_state[lk] = expected_lang_lbl
elif "_pending_draft_name_sync" in st.session_state:
    new_dn = st.session_state.pop("_pending_draft_name_sync")
    st.session_state["pkt_draft_name_input"] = new_dn
    st.session_state["pkt_export_draft_name_input"] = new_dn


# ─────────────────────────────────────────────────────────────────────────────
# 2. SCREEN 0: THE GATEWAY (HOME SCREEN)
# ─────────────────────────────────────────────────────────────────────────────

if st.session_state["nav_view"] == "home":
    render_clean_html(
        """
        <div style="text-align: center; margin-top: 0.5rem; margin-bottom: 2.0rem;">
            <div style="font-size: 2.25rem; font-weight: 800; color: #0f172a; letter-spacing: -0.025em; line-height: 1.15; margin: 0 0 0.25rem 0;">
                Curriculum Design Studio
            </div>
            <div style="font-size: 1.22rem; font-weight: 600; color: #2563eb; font-style: italic; margin: 0 0 0.65rem 0;">
                What would you like to create today?
            </div>
            <div style="width: 44px; height: 3px; background: #93c5fd; border-radius: 2px; margin: 0 auto 0.65rem auto;"></div>
            <div style="font-size: 0.92rem; color: #64748b; font-weight: 400; letter-spacing: 0.01em;">
                Select one of the options below to get started!
            </div>
        </div>
        """
    )

    h_col1, h_col2 = st.columns(2)

    with h_col1:
        render_clean_html(
            """
            <div class="hero-card hero-blue">
                <span class="hero-title" style="color: #1d4ed8;">Packet Builder</span>
                <span class="hero-desc">
                    Customize 2-page, 3-page, or chapter packets, page-by-page. Then export them as PDFs!
                </span>
            </div>
            """
        )
        if st.button("Packet Builder", use_container_width=True, key="btn_hero_packet"):
            st.session_state["nav_view"] = "packet"
            st.rerun()

    with h_col2:
        render_clean_html(
            """
            <div class="hero-card hero-indigo">
                <span class="hero-title" style="color: #4338ca;">Worksheet Gallery</span>
                <span class="hero-desc">
                    Explore the full run of available strategies, and print individual student handouts!
                </span>
            </div>
            """
        )
        if st.button("Worksheet Gallery", use_container_width=True, key="btn_hero_gallery"):
            st.session_state["nav_view"] = "gallery"
            st.session_state["gal_active_tile_code"] = None
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# 3. PATH A: MODULAR CURRICULUM PACKET BUILDER
# ─────────────────────────────────────────────────────────────────────────────

elif st.session_state["nav_view"] == "packet":

    # Breadcrumb Header
    b_col1, b_col2, b_col_lang, b_col3, b_col4 = st.columns([1.05, 2.00, 1.50, 0.90, 0.85])
    with b_col1:
        if st.button("<- Main Menu", use_container_width=True, key="btn_back_packet"):
            st.session_state["nav_view"] = "home"
            st.rerun()
    with b_col2:
        render_clean_html(
            f"""
            <div style="display: flex; align-items: center; min-height: 38px; overflow: hidden;">
                <span class="badge-pill" style="font-size: 0.82rem; padding: 0.28rem 0.65rem; margin-right: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; box-sizing: border-box;">
                    <b>Pathway 1:</b> Modular Packet Builder &bull; Chapter {selected_ch_num:02d}
                </span>
            </div>
            """
        )
    with b_col_lang:
        st.markdown("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Language</div>", unsafe_allow_html=True)
        render_language_radio("Handout Language", key="packet_lang_toggle", label_visibility="collapsed")
    with b_col3:
        with st.popover("Context", use_container_width=True):
            st.markdown(f"**Curriculum Unit:** {display_unit}")
            st.markdown(f"**Essential Question:** *\"{eq_text}\"*")
            st.markdown(f"**Google Drive Folder:** `{ROOT_FOLDER_NAME}`")
    with b_col4:
        if st.button("Log Out", key="packet_logout_btn", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

    # Group active chapter's subsections into Major Sections (e.g., Sec 1: 1.1–1.4, Sec 2: 2.1–2.4)
    major_groups = group_sections_by_major(ch_sections)
    major_keys_avail = [g["major_key"] for g in major_groups]
    major_group_map = {g["major_key"]: g for g in major_groups}

    def _normalize_session_tray():
        raw_list = st.session_state.get("tray_pages") or []
        normed = []
        for p in raw_list:
            if isinstance(p, dict) and isinstance(p.get("blocks"), list) and p["blocks"]:
                normed.append(p)
            elif isinstance(p, dict) and p.get("section_meta"):
                normed.append({
                    "page_mode": "standalone",
                    "spread_id": "",
                    "spread_side": "left",
                    "major_section": "",
                    "blocks": get_page_blocks(p),
                })
        st.session_state["tray_pages"] = normed

    def _build_major_spread(major_key: str) -> List[Dict[str, Any]]:
        grp = major_group_map.get(major_key) or (major_groups[0] if major_groups else None)
        if not grp:
            return []
        return build_major_section_spread_pages(
            sections_in_major=grp["sections"],
            chapter_num=selected_ch_num,
            major_key=grp["major_key"],
            resolve_md_fn=resolve_file_path,
            is_scaffolded=False,
        )

    def _build_chapter_spreads() -> List[Dict[str, Any]]:
        all_pages: List[Dict[str, Any]] = []
        for grp in major_groups:
            all_pages.extend(
                build_major_section_spread_pages(
                    sections_in_major=grp["sections"],
                    chapter_num=selected_ch_num,
                    major_key=grp["major_key"],
                    resolve_md_fn=resolve_file_path,
                    is_scaffolded=False,
                )
            )
        return all_pages

    def _build_standalone_section_pages(sec_target: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not sec_target:
            return []
        sec_p = resolve_file_path(sec_target.get("md_file"))
        sec_md = sec_p.read_text(encoding="utf-8") if sec_p.exists() else ""
        return [
            {
                "page_mode": "standalone",
                "spread_id": "",
                "spread_side": "left",
                "major_section": "",
                "blocks": [{
                    "section_meta": sec_target,
                    "strategy_type": "reading_organizer",
                    "strategy_code": "read_01_cause_effect",
                    "is_scaffolded": False,
                    "raw_passage_md": sec_md,
                    "cloze_density": "standard",
                    "selected_paragraphs": None,
                }],
            },
            {
                "page_mode": "standalone",
                "spread_id": "",
                "spread_side": "right",
                "major_section": "",
                "blocks": [{
                    "section_meta": sec_target,
                    "strategy_type": "central_idea",
                    "strategy_code": "ci_01_subheading_gist",
                    "is_scaffolded": False,
                    "raw_passage_md": sec_md,
                    "cloze_density": "standard",
                    "selected_paragraphs": None,
                }],
            },
        ]

    # Persistent non-widget packet options (survive view switches when widgets unmount)
    if "pkt_include_cover" not in st.session_state:
        st.session_state["pkt_include_cover"] = False
    if "pkt_cover_style" not in st.session_state:
        st.session_state["pkt_cover_style"] = "central_idea_tracker"
    if "pkt_footer_style" not in st.session_state:
        st.session_state["pkt_footer_style"] = "gb_01_points_stamp"
    if "pkt_scope_choice" not in st.session_state:
        st.session_state["pkt_scope_choice"] = "Major Section Spread (2 Pages)"

    # Initialize Page Tray state if not present (Default: 2-Page Major-Section Spread for Section 1)
    if "tray_pages" not in st.session_state or st.session_state.get("tray_chapter_num") != selected_ch_num:
        first_mkey = major_keys_avail[0] if major_keys_avail else "1"
        st.session_state["tray_pages"] = _build_major_spread(first_mkey)
        st.session_state["tray_chapter_num"] = selected_ch_num
        st.session_state["active_tray_idx"] = 0
        st.session_state["active_block_idx"] = 0
        st.session_state["selected_major_key"] = first_mkey
        st.session_state["pkt_scope_choice"] = "Major Section Spread (2 Pages)"
        st.session_state["packet_scope_radio"] = "Major Section Spread (2 Pages)"
        st.session_state["pkt_include_cover"] = False
        st.session_state["include_cover_toggle"] = False
        st.session_state.pop("cached_modular_result", None)
    else:
        _normalize_session_tray()

    if "include_cover_toggle" not in st.session_state:
        st.session_state["include_cover_toggle"] = bool(st.session_state.get("pkt_include_cover", False))
    if "cover_style_select" not in st.session_state:
        st.session_state["cover_style_select"] = st.session_state.get("pkt_cover_style", "central_idea_tracker")
    if "footer_style_select" not in st.session_state:
        st.session_state["footer_style_select"] = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")
    if "selected_major_key" not in st.session_state or st.session_state["selected_major_key"] not in major_group_map:
        st.session_state["selected_major_key"] = major_keys_avail[0] if major_keys_avail else "1"

    tray_pages = st.session_state.get("tray_pages") or []
    st.session_state["tray_pages"] = tray_pages
    raw_tray_idx = st.session_state.get("active_tray_idx", 0)
    if not isinstance(raw_tray_idx, int) or raw_tray_idx < 0:
        raw_tray_idx = 0
    if tray_pages and raw_tray_idx >= len(tray_pages):
        raw_tray_idx = len(tray_pages) - 1
    elif not tray_pages:
        raw_tray_idx = 0
    st.session_state["active_tray_idx"] = raw_tray_idx
    active_idx = raw_tray_idx

    # Clamp active_block_idx within active page's blocks
    active_page_blocks = get_page_blocks(tray_pages[active_idx]) if (tray_pages and 0 <= active_idx < len(tray_pages)) else []
    raw_blk_idx = st.session_state.get("active_block_idx", 0)
    if not isinstance(raw_blk_idx, int) or raw_blk_idx < 0:
        raw_blk_idx = 0
    if active_page_blocks and raw_blk_idx >= len(active_page_blocks):
        raw_blk_idx = len(active_page_blocks) - 1
    elif not active_page_blocks:
        raw_blk_idx = 0
    st.session_state["active_block_idx"] = raw_blk_idx
    active_block_idx = raw_blk_idx

    # ── Save & Resume Packet Drafts Bar ──
    saved_drafts = _get_saved_drafts_cached(force_refresh=False)
    cur_draft_id = st.session_state.get("active_draft_id", "")
    cur_draft_name = st.session_state.get("active_draft_name", "")
    cur_draft_saved_at = st.session_state.get("active_draft_saved_at", "")
    default_draft_title = cur_draft_name or f"Chapter {selected_ch_num:02d} Packet ({st.session_state.get('pkt_scope_choice', 'Spread').split('(')[0].strip()})"
    if "pkt_draft_name_input" not in st.session_state:
        st.session_state["pkt_draft_name_input"] = default_draft_title

    with st.container(border=True):
        if cur_draft_id and cur_draft_saved_at:
            status_badge_html = (
                f'<span class="badge-pill" style="background: #dcfce7; color: #166534; font-size: 0.76rem; padding: 0.18rem 0.60rem;">'
                f'Saved Draft: {cur_draft_name} &bull; {format_saved_timestamp(cur_draft_saved_at)}'
                f'</span>'
            )
        else:
            status_badge_html = (
                '<span class="badge-pill badge-gray" style="font-size: 0.76rem; padding: 0.18rem 0.60rem;">'
                'Unsaved Working Draft'
                '</span>'
            )
        render_clean_html(
            f'<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.45rem;">'
            f'<span style="font-size: 0.86rem; font-weight: 700; color: #0f172a;">Save &amp; Resume Packet Drafts</span>'
            f'{status_badge_html}'
            f'</div>'
        )

        sv_c1, sv_c2, sv_c3 = st.columns([2.1, 0.85, 0.85])
        with sv_c1:
            draft_name_val = st.text_input(
                "Packet Draft Name",
                key="pkt_draft_name_input",
                placeholder="e.g., Ch 05 Full Unit Booklet (Period 2)",
                label_visibility="collapsed",
            )
        with sv_c2:
            save_btn_lbl = "Update Saved Draft" if (cur_draft_id and draft_name_val.strip() == cur_draft_name) else "Save Draft"
            if st.button(save_btn_lbl, key="btn_save_pkt_draft", type="primary", use_container_width=True, disabled=(not tray_pages)):
                with st.spinner("Saving packet draft..."):
                    sv_res = _save_active_packet_draft(draft_name_val, save_as_new=False)
                if sv_res.get("saved_drive"):
                    st.session_state["pkt_save_flash"] = ("success", f"Saved '{sv_res['draft']['name']}' to Google Drive and local storage.")
                elif sv_res.get("saved_local"):
                    st.session_state["pkt_save_flash"] = ("info", f"Saved '{sv_res['draft']['name']}' locally. (Google Drive sync unavailable right now; you can also download a .json backup below.)")
                else:
                    st.session_state["pkt_save_flash"] = ("error", "Could not save draft. Use Download Draft (.json) below as a backup.")
                st.rerun()
        with sv_c3:
            if st.button("Save as Copy", key="btn_save_pkt_copy", use_container_width=True, disabled=(not tray_pages)):
                copy_title = draft_name_val.strip() or default_draft_title
                if copy_title == cur_draft_name:
                    copy_title = f"{copy_title} (Copy)"
                with st.spinner("Saving copy of packet draft..."):
                    sv_res = _save_active_packet_draft(copy_title, save_as_new=True)
                if sv_res.get("saved_drive"):
                    st.session_state["pkt_save_flash"] = ("success", f"Saved new draft '{sv_res['draft']['name']}' to Google Drive.")
                elif sv_res.get("saved_local"):
                    st.session_state["pkt_save_flash"] = ("info", f"Saved new draft '{sv_res['draft']['name']}' locally.")
                st.rerun()

        if st.session_state.get("pkt_save_flash"):
            f_lvl, f_msg = st.session_state.pop("pkt_save_flash")
            if f_lvl == "success":
                st.success(f_msg)
            elif f_lvl == "info":
                st.info(f_msg)
            else:
                st.error(f_msg)

        with st.expander(f"Saved Packets Library ({len(saved_drafts)} Saved) — Load, Manage, or Backup (.json)", expanded=False):
            lib_top1, lib_top2 = st.columns([2.6, 1.0])
            with lib_top1:
                st.caption(f"Drafts sync automatically to Google Drive (`{ROOT_FOLDER_NAME}/_Saved Packet Drafts`) so you can close out and resume anytime.")
            with lib_top2:
                if st.button("Refresh Saved List", key="btn_refresh_drafts", use_container_width=True):
                    with st.spinner("Checking Google Drive for saved drafts..."):
                        _get_saved_drafts_cached(force_refresh=True)
                    st.rerun()

            if not saved_drafts:
                st.info("No saved packet drafts yet. Enter a name above and click Save Draft to keep your current selections.")
            else:
                for d_idx, d_item in enumerate(saved_drafts):
                    did = d_item["draft_id"]
                    d_name = d_item["name"]
                    d_ch = d_item["chapter_num"]
                    d_pgs = d_item["page_count"] + (1 if d_item.get("include_cover") else 0)
                    d_secs = d_item.get("section_codes") or []
                    sec_span = f"Sec {d_secs[0]}–{d_secs[-1]}" if len(d_secs) > 1 else (f"Sec {d_secs[0]}" if d_secs else "")
                    d_lang = "ES" if d_item.get("handout_language") == "es" else "EN"
                    d_ts = format_saved_timestamp(d_item.get("saved_at", ""))
                    d_src = d_item.get("source", "Local")
                    is_loaded_now = (did == cur_draft_id)

                    row_c1, row_c2, row_c3 = st.columns([2.8, 0.7, 0.65])
                    with row_c1:
                        active_pill = '<span class="badge-pill" style="background: #dbeafe; color: #1e3a8a; font-size: 0.68rem; padding: 1px 6px; margin-left: 4px;">Open</span>' if is_loaded_now else ""
                        src_bg = "#dcfce7" if d_src == "Google Drive" else "#f1f5f9"
                        src_fg = "#166534" if d_src == "Google Drive" else "#475569"
                        render_clean_html(
                            f'<div style="padding: 0.25rem 0;">'
                            f'<div style="font-size: 0.88rem; font-weight: 700; color: #0f172a;">{d_name}{active_pill}</div>'
                            f'<div style="font-size: 0.75rem; color: #475569;">'
                            f'Ch {d_ch:02d} &bull; {d_pgs} pgs{" &bull; " + sec_span if sec_span else ""} &bull; {d_lang} &bull; Saved {d_ts} '
                            f'<span style="background: {src_bg}; color: {src_fg}; padding: 1px 6px; border-radius: 999px; font-size: 0.68rem; font-weight: 600; margin-left: 4px;">{d_src}</span>'
                            f'</div>'
                            f'</div>'
                        )
                    with row_c2:
                        if st.button("Load", key=f"btn_load_draft_{d_idx}_{did}", type=("secondary" if is_loaded_now else "primary"), use_container_width=True):
                            try:
                                raw_draft = load_packet_draft(did, drive_file_id=d_item.get("drive_file_id", ""))
                                hydrated = deserialize_packet_draft(raw_draft, chapters_map, resolve_md_fn=resolve_file_path)
                                _apply_hydrated_draft_to_session(hydrated)
                                st.session_state["pkt_save_flash"] = ("success", f"Loaded saved packet '{hydrated['name']}'.")
                                st.rerun()
                            except Exception as load_err:
                                st.error(f"Could not load draft '{d_name}': {load_err}")
                    with row_c3:
                        if st.button("Delete", key=f"btn_del_draft_{d_idx}_{did}", use_container_width=True):
                            delete_packet_draft(did, drive_file_id=d_item.get("drive_file_id", ""))
                            if cur_draft_id == did:
                                st.session_state["active_draft_id"] = ""
                                st.session_state["active_draft_saved_at"] = ""
                            _get_saved_drafts_cached(force_refresh=True)
                            st.rerun()

            st.markdown("<hr style='margin: 0.55rem 0; border: none; border-top: 1px solid #e2e8f0;'/>", unsafe_allow_html=True)
            bk_c1, bk_c2 = st.columns([1.15, 1.85])
            with bk_c1:
                cur_export_json = json.dumps(
                    serialize_packet_draft(
                        name=draft_name_val.strip() or default_draft_title,
                        tray_pages=tray_pages,
                        chapter_num=selected_ch_num,
                        packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
                        selected_major_key=st.session_state.get("selected_major_key", "1"),
                        handout_language=st.session_state.get("handout_language", "en"),
                        include_cover=bool(st.session_state.get("pkt_include_cover", False)),
                        cover_style=st.session_state.get("pkt_cover_style", "central_idea_tracker"),
                        footer_style=st.session_state.get("pkt_footer_style", "gb_01_points_stamp"),
                        draft_id=cur_draft_id or None,
                    ),
                    indent=2,
                    ensure_ascii=False,
                )
                safe_dl_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", (draft_name_val.strip() or f"Ch{selected_ch_num:02d}_Packet_Draft"))
                st.download_button(
                    "Download Draft (.json)",
                    data=cur_export_json.encode("utf-8"),
                    file_name=f"{safe_dl_name}.json",
                    mime="application/json",
                    use_container_width=True,
                    help="Save a portable backup file of your current packet selections to your computer.",
                )
            with bk_c2:
                uploaded_draft = st.file_uploader(
                    "Import Packet Draft (.json)",
                    type=["json"],
                    key="pkt_import_draft_uploader",
                    label_visibility="collapsed",
                )
                if uploaded_draft is not None:
                    up_sig = f"{uploaded_draft.name}_{uploaded_draft.size}"
                    if st.session_state.get("_last_imported_draft_sig") != up_sig:
                        try:
                            parsed_up = json.loads(uploaded_draft.getvalue().decode("utf-8"))
                            hydrated_up = deserialize_packet_draft(parsed_up, chapters_map, resolve_md_fn=resolve_file_path)
                            st.session_state["_last_imported_draft_sig"] = up_sig
                            _apply_hydrated_draft_to_session(hydrated_up)
                            st.session_state["pkt_save_flash"] = ("success", f"Imported packet draft '{hydrated_up['name']}'.")
                            st.rerun()
                        except Exception as imp_err:
                            st.error(f"Could not import draft file: {imp_err}")

    # ── Step 1: Packet Scope & Spread Presets ──
    st.markdown("#### Step 1: Packet Scope & 2-Page Spread Presets")

    def _clear_editor_widget_states():
        for k in list(st.session_state.keys()):
            if k.startswith("ed_page_") or k.startswith("ed_blk_"):
                del st.session_state[k]
        st.session_state.pop("cached_modular_result", None)

    SCOPE_OPTIONS = [
        "Major Section Spread (2 Pages)",
        "Chapter Booklet (2-Page Spreads)",
        "Standalone Pages (1 Section / Page)",
    ]
    if st.session_state.get("pkt_scope_choice") not in SCOPE_OPTIONS:
        st.session_state["pkt_scope_choice"] = SCOPE_OPTIONS[0]
    if st.session_state.get("packet_scope_radio") not in SCOPE_OPTIONS:
        st.session_state["packet_scope_radio"] = st.session_state["pkt_scope_choice"]

    def _apply_packet_scope(scope_name: str, major_key_override: Optional[str] = None):
        _clear_editor_widget_states()
        st.session_state["pkt_scope_choice"] = scope_name
        if scope_name == "Chapter Booklet (2-Page Spreads)":
            st.session_state["tray_pages"] = _build_chapter_spreads()
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = True
            st.session_state["include_cover_toggle"] = True
        elif scope_name == "Standalone Pages (1 Section / Page)":
            cur_sec = None
            if tray_pages and 0 <= active_idx < len(tray_pages):
                blks = get_page_blocks(tray_pages[active_idx])
                if blks:
                    cur_sec = blks[0].get("section_meta")
            sec_target = cur_sec or (ch_sections[0] if ch_sections else None)
            st.session_state["tray_pages"] = _build_standalone_section_pages(sec_target)
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = False
            st.session_state["include_cover_toggle"] = False
        else:
            mkey = major_key_override or st.session_state.get("selected_major_key") or (major_keys_avail[0] if major_keys_avail else "1")
            st.session_state["selected_major_key"] = mkey
            st.session_state["tray_pages"] = _build_major_spread(mkey)
            st.session_state["active_tray_idx"] = 0
            st.session_state["active_block_idx"] = 0
            st.session_state["pkt_include_cover"] = False
            st.session_state["include_cover_toggle"] = False

    def on_packet_scope_change():
        scope = st.session_state.get("packet_scope_radio")
        _apply_packet_scope(scope)

    def on_major_section_select_change():
        mkey = st.session_state.get("packet_major_sec_select")
        if mkey in major_group_map:
            st.session_state["selected_major_key"] = mkey
            st.session_state["packet_scope_radio"] = "Major Section Spread (2 Pages)"
            _apply_packet_scope("Major Section Spread (2 Pages)", major_key_override=mkey)

    sc_c1, sc_c2, sc_c3 = st.columns([1.55, 0.95, 0.70])
    with sc_c1:
        packet_scope = st.radio(
            "Packet Scope:",
            options=SCOPE_OPTIONS,
            horizontal=True,
            key="packet_scope_radio",
            on_change=on_packet_scope_change,
        )
    with sc_c2:
        if major_groups:
            cur_mkey = st.session_state.get("selected_major_key", major_keys_avail[0])
            m_idx = major_keys_avail.index(cur_mkey) if cur_mkey in major_keys_avail else 0
            st.selectbox(
                "Target Major Section:",
                options=major_keys_avail,
                index=m_idx,
                format_func=lambda k: major_group_map[k]["label"],
                key="packet_major_sec_select",
                on_change=on_major_section_select_change,
                help="Auto-packs all subsections in this major section onto a 2-page spread.",
            )
    with sc_c3:
        render_language_radio("Handout Language:", key="cfg_lang_radio", label_visibility="visible")

    def on_click_preset_major_spread():
        mkey = st.session_state.get("selected_major_key") or (major_keys_avail[0] if major_keys_avail else "1")
        st.session_state["packet_scope_radio"] = "Major Section Spread (2 Pages)"
        _apply_packet_scope("Major Section Spread (2 Pages)", major_key_override=mkey)

    def on_click_preset_full_unit():
        st.session_state["packet_scope_radio"] = "Chapter Booklet (2-Page Spreads)"
        _apply_packet_scope("Chapter Booklet (2-Page Spreads)")

    def on_click_preset_standalone():
        st.session_state["packet_scope_radio"] = "Standalone Pages (1 Section / Page)"
        _apply_packet_scope("Standalone Pages (1 Section / Page)")

    p_c1, p_c2, p_c3 = st.columns(3)
    with p_c1:
        cur_m_lbl = major_group_map.get(st.session_state.get("selected_major_key", ""), {}).get("label", "Section 1")
        st.button(
            f"2-Page Spread: {cur_m_lbl}",
            use_container_width=True,
            key="preset_major_spread",
            on_click=on_click_preset_major_spread,
        )
    with p_c2:
        st.button(
            f"Full Chapter Booklet ({len(major_groups)} Spreads + Cover)",
            use_container_width=True,
            key="preset_full_unit",
            on_click=on_click_preset_full_unit,
        )
    with p_c3:
        st.button(
            "Standalone 1-Section-Per-Page",
            use_container_width=True,
            key="preset_standalone",
            on_click=on_click_preset_standalone,
        )

    # Helper: find spread partner index (Left <-> Right) for a page in tray_pages
    def _find_spread_partner_idx(pages_list: List[Dict[str, Any]], idx: int) -> Optional[int]:
        if not (0 <= idx < len(pages_list)):
            return None
        p = pages_list[idx]
        sid = p.get("spread_id")
        side = p.get("spread_side")
        if p.get("page_mode") != "packed" or not sid:
            return None
        target_side = "right" if side == "left" else "left"
        # Check adjacent first
        for cand in (idx + 1, idx - 1):
            if 0 <= cand < len(pages_list):
                cp = pages_list[cand]
                if cp.get("spread_id") == sid and cp.get("spread_side") == target_side:
                    return cand
        for j, cp in enumerate(pages_list):
            if j != idx and cp.get("spread_id") == sid and cp.get("spread_side") == target_side:
                return j
        return None

    # Re-read tray_pages in case a callback updated it
    tray_pages = st.session_state.get("tray_pages") or []
    total_pages = len(tray_pages)
    if tray_pages and active_idx >= total_pages:
        active_idx = total_pages - 1
        st.session_state["active_tray_idx"] = active_idx

    # ── Step 2: Dynamic Horizontal Spread & Page Tray ──
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    include_cov_now = bool(st.session_state.get("pkt_include_cover", False) and total_pages >= 2)
    total_with_cover = total_pages + (1 if include_cov_now else 0)
    total_sheets = (total_with_cover + 1) // 2

    t_head_c1, t_head_c2 = st.columns([2.3, 1.7])
    with t_head_c1:
        st.markdown("#### Step 2: Dynamic Spread & Page Tray — Live Preview & Pack Subsections")
        st.caption("Subsections inside the same major section share a 2-page spread. Click any page tile to edit its subsection blocks; click the active tile again for a full-size preview.")
    with t_head_c2:
        if total_pages > 4:
            jp_prev, jp_sel, jp_next = st.columns([0.6, 2.2, 0.6])
            with jp_prev:
                if st.button("◀", key="btn_tray_prev_quick", help="Previous Page", disabled=(active_idx == 0), use_container_width=True):
                    st.session_state["active_tray_idx"] = max(0, active_idx - 1)
                    st.session_state["active_block_idx"] = 0
                    st.rerun()
            with jp_sel:
                def on_tray_jump_change():
                    val = st.session_state.get("tray_jump_selector")
                    if isinstance(val, int) and 0 <= val < len(st.session_state.get("tray_pages", [])):
                        st.session_state["active_tray_idx"] = val
                        st.session_state["active_block_idx"] = 0

                def _fmt_tray_jump(idx: int) -> str:
                    pg = tray_pages[idx]
                    blks = get_page_blocks(pg)
                    codes = ", ".join(str(b.get("section_meta", {}).get("section_code", "?")) for b in blks)
                    side_t = "Left" if pg.get("spread_side") == "left" else "Right"
                    mode_t = f" ({side_t})" if pg.get("page_mode") == "packed" else ""
                    return f"Page {idx+1}{mode_t}: Sec {codes}"

                st.session_state["tray_jump_selector"] = active_idx
                st.selectbox(
                    "Quick Jump:",
                    options=list(range(total_pages)),
                    format_func=_fmt_tray_jump,
                    key="tray_jump_selector",
                    on_change=on_tray_jump_change,
                    label_visibility="collapsed",
                )
            with jp_next:
                if st.button("▶", key="btn_tray_next_quick", help="Next Page", disabled=(active_idx >= total_pages - 1), use_container_width=True):
                    st.session_state["active_tray_idx"] = min(total_pages - 1, active_idx + 1)
                    st.session_state["active_block_idx"] = 0
                    st.rerun()

    # Render horizontal sequence of live page preview tiles
    tray_cols = st.columns(total_pages + 1 if total_pages > 0 else 1)
    preview_modal_target = None

    for i, p in enumerate(tray_pages):
        with tray_cols[i]:
            is_active = (i == active_idx)
            p_blocks = get_page_blocks(p)
            n_blks = len(p_blocks)
            p_mode = p.get("page_mode", "standalone")
            p_side = p.get("spread_side", "left")
            sec_codes_list = [str(b.get("section_meta", {}).get("section_code", "?")) for b in p_blocks]
            codes_disp = ", ".join(sec_codes_list) if len(sec_codes_list) <= 3 else f"{sec_codes_list[0]}–{sec_codes_list[-1]}"
            _, _, fill_pct = estimate_page_fill_pct(p)
            fill_clamped = min(100, max(8, fill_pct))
            fill_color = "#10b981" if fill_pct <= 92 else ("#f59e0b" if fill_pct <= 106 else "#ef4444")

            if p_mode == "packed":
                side_pill = "Left Pg" if p_side == "left" else "Right Pg"
            else:
                side_pill = "Standalone"

            if is_active:
                status_pill = '<span class="badge-pill" style="font-size: 0.65rem; padding: 2px 6px; background: #1e3a8a; color: #ffffff; font-weight: 700;">Editing</span>'
            else:
                status_pill = f'<span class="badge-pill badge-gray" style="font-size: 0.65rem; padding: 2px 6px;">{side_pill}</span>'

            # Build miniature visual mockup: single SVG thumbnail for 1 block, stacked mini-cards for 2+ blocks
            if n_blks == 1:
                b0 = p_blocks[0]
                t_match = get_tile_by_code(b0.get("strategy_code", ""))
                clean_thumb = re.sub(r">\s*\n\s*<", "><", re.sub(r"\n\s*", " ", t_match["thumbnail_svg"].strip())) if t_match else ""
                b0_name = t_match["name"] if t_match else b0.get("strategy_code", "").replace("_", " ").title()
                scaf_tag = '<span class="badge-pill badge-scaf" style="font-size: 0.62rem; padding: 0px 4px; margin-left: 3px;">Scaf</span>' if b0.get("is_scaffolded") else ""
                sub_line_html = f"{b0_name} {scaf_tag}"
                mockup_inner_html = clean_thumb
            else:
                mini_cards = []
                for b in p_blocks:
                    bc = str(b.get("section_meta", {}).get("section_code", "?"))
                    tm = get_tile_by_code(b.get("strategy_code", ""))
                    bn = tm["name"] if tm else b.get("strategy_code", "").replace("_", " ").title()
                    accent = "#d97706" if b.get("is_scaffolded") else "#1e3a8a"
                    mini_cards.append(
                        f'<div style="width: 100%; background: #f8fafc; border: 1px solid #cbd5e1; border-left: 3px solid {accent}; border-radius: 3px; padding: 3px 5px; box-sizing: border-box; text-align: left;">'
                        f'<div style="font-size: 0.66rem; font-weight: 700; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Sec {bc} &bull; {bn}</div>'
                        f'<div style="height: 2px; background: #cbd5e1; border-radius: 1px; margin-top: 2px; width: 82%;"></div>'
                        f'</div>'
                    )
                sub_line_html = f"{n_blks} Sections Stacked ({fill_pct}% fit)"
                mockup_inner_html = f'<div style="width: 100%; height: 100%; display: flex; flex-direction: column; justify-content: space-evenly; gap: 3px;">{"".join(mini_cards)}</div>'

            card_border = "border: 2.5px solid #1e3a8a; background: #f0f7ff;" if is_active else "border: 1.5px solid #cbd5e1; background: #ffffff;"
            card_shadow = "box-shadow: 0 4px 12px rgba(30, 58, 138, 0.12);" if is_active else "box-shadow: 0 1px 3px rgba(0,0,0,0.05);"
            header_pr = "26px" if len(tray_pages) > 1 else "0px"

            tile_html = (
                f'<div class="tray-preview-card {"tray-preview-active" if is_active else ""}" style="{card_border} {card_shadow}">'
                f'<div>'
                f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.25rem; padding-right: {header_pr};">'
                f'<span style="font-size: 0.84rem; font-weight: 700; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Pg {i+1}: Sec {codes_disp}</span>'
                f'{status_pill}'
                f'</div>'
                f'<div style="font-size: 0.74rem; font-weight: 600; color: #334155; margin-bottom: 0.25rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">'
                f'{sub_line_html}'
                f'</div>'
                f'<div class="tray-sheet-mockup">'
                f'{mockup_inner_html}'
                f'</div>'
                f'<div style="width: 100%; height: 4px; background: #e2e8f0; border-radius: 3px; overflow: hidden; margin-top: 3px;">'
                f'<div style="width: {fill_clamped}%; height: 100%; background: {fill_color};"></div>'
                f'</div>'
                f'</div>'
                f'<div style="font-size: 0.68rem; color: #64748b; text-align: center; margin-top: 0.2rem;">'
                f'{"Click again for full preview" if is_active else "Click to edit page"}'
                f'</div>'
                f'</div>'
            )
            render_clean_html(tile_html)

            # 1. Full-tile button overlay (two-state click)
            tile_acc_label = f"Page {i+1}: Sec {codes_disp} ({'Active - Click to Zoom' if is_active else 'Click to Edit'})"
            if st.button(tile_acc_label, key=f"btn_tray_tile_{i}", use_container_width=True):
                if i != active_idx:
                    st.session_state["active_tray_idx"] = i
                    st.session_state["active_block_idx"] = 0
                    st.rerun()
                else:
                    preview_modal_target = (p, i + 1)

            # 2. Delete 'X' button on the tile (only if total_pages > 1)
            if len(tray_pages) > 1:
                if st.button("✕", key=f"btn_tray_del_{i}", help=f"Remove Page {i+1} from packet"):
                    _clear_editor_widget_states()
                    tray_pages.pop(i)
                    st.session_state["active_tray_idx"] = max(0, min(active_idx, len(tray_pages) - 1))
                    st.session_state["active_block_idx"] = 0
                    st.rerun()

    # "+ Add Spread / Page" Slot at end of tray
    with tray_cols[-1 if total_pages > 0 else 0]:
        add_card_html = (
            '<div class="tray-add-card">'
            '<div style="font-size: 1.55rem; font-weight: 700; color: #1e3a8a; line-height: 1; margin-bottom: 0.35rem;">+</div>'
            '<div style="font-size: 0.86rem; font-weight: 700; color: #0f172a; margin-bottom: 0.25rem;">Add Major Spread</div>'
            '<div style="font-size: 0.72rem; color: #64748b; line-height: 1.35;">Append next 2-page major section spread</div>'
            '</div>'
        )
        render_clean_html(add_card_html)
        if st.button("+ Add Major Spread", key="btn_add_tray_page", use_container_width=True):
            _clear_editor_widget_states()
            used_majors = {p.get("major_section") for p in tray_pages if p.get("major_section")}
            next_mkey = next((k for k in major_keys_avail if k not in used_majors), major_keys_avail[0] if major_keys_avail else "1")
            new_spread = _build_major_spread(next_mkey)
            if new_spread:
                # Give unique spread_id if major section already exists in tray
                base_sid = new_spread[0]["spread_id"]
                existing_sids = {p.get("spread_id") for p in tray_pages}
                suffix = 2
                final_sid = base_sid
                while final_sid in existing_sids:
                    final_sid = f"{base_sid}_v{suffix}"
                    suffix += 1
                for sp in new_spread:
                    sp["spread_id"] = final_sid
                st.session_state["tray_pages"].extend(new_spread)
                st.session_state["active_tray_idx"] = len(st.session_state["tray_pages"]) - len(new_spread)
                st.session_state["active_block_idx"] = 0
            st.rerun()

    # Compact secondary action row under tray: Add Standalone Page
    add_bar_c1, add_bar_c2 = st.columns([2.6, 1.0])
    with add_bar_c1:
        cover_note = " (includes Front Cover for facing-page double-sided spreads)" if include_cov_now else ""
        st.caption(f"Total Packet: {total_with_cover} pages ({total_sheets} double-sided sheets){cover_note}")
    with add_bar_c2:
        if st.button("+ Add Standalone Page (1 Sec)", key="btn_add_standalone_page", use_container_width=True):
            _clear_editor_widget_states()
            fallback_sec = ch_sections[0] if ch_sections else {}
            last_blks = get_page_blocks(tray_pages[-1]) if tray_pages else []
            sec_target = last_blks[-1]["section_meta"] if last_blks else fallback_sec
            sec_p = resolve_file_path(sec_target.get("md_file"))
            sec_md = sec_p.read_text(encoding="utf-8") if sec_p.exists() else ""
            st.session_state["tray_pages"].append({
                "page_mode": "standalone",
                "spread_id": "",
                "spread_side": "left",
                "major_section": "",
                "blocks": [{
                    "section_meta": sec_target,
                    "strategy_type": "central_idea",
                    "strategy_code": "ci_01_subheading_gist",
                    "is_scaffolded": False,
                    "raw_passage_md": sec_md,
                    "cloze_density": "standard",
                    "selected_paragraphs": None,
                }],
            })
            st.session_state["active_tray_idx"] = len(st.session_state["tray_pages"]) - 1
            st.session_state["active_block_idx"] = 0
            st.rerun()

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

    # ── Active Page & Subsection Block Editor Container ──
    if tray_pages and 0 <= active_idx < len(tray_pages):
        active_p = tray_pages[active_idx]
        active_blocks = get_page_blocks(active_p)
        active_p["blocks"] = active_blocks
        if active_block_idx >= len(active_blocks):
            active_block_idx = max(0, len(active_blocks) - 1)
            st.session_state["active_block_idx"] = active_block_idx

        partner_idx = _find_spread_partner_idx(tray_pages, active_idx)
        is_packed_spread = (active_p.get("page_mode") == "packed" and partner_idx is not None)
        cur_side = active_p.get("spread_side", "left")
        _, _, cur_fill_pct = estimate_page_fill_pct(active_p)

        with st.container(border=True):
            # Header bar for active page
            side_desc = "Left Page (with Name/Date Header)" if (active_p.get("page_mode") == "packed" and cur_side == "left") else ("Right Page (No Name Header)" if active_p.get("page_mode") == "packed" else "Standalone Full Page")
            fill_badge_bg = "#dcfce7" if cur_fill_pct <= 92 else ("#fef3c7" if cur_fill_pct <= 106 else "#fee2e2")
            fill_badge_fg = "#166534" if cur_fill_pct <= 92 else ("#92400e" if cur_fill_pct <= 106 else "#991b1b")
            render_clean_html(
                f"""
                <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.6rem;">
                    <span style="font-size: 1.05rem; font-weight: 700; color: #1e3a8a;">
                        Editing Page {active_idx + 1} of {total_pages}
                    </span>
                    <span class="badge-pill badge-gray">{side_desc}</span>
                    <span class="badge-pill" style="background: {fill_badge_bg}; color: {fill_badge_fg};">Est. Page Fit: {cur_fill_pct}%</span>
                </div>
                """
            )

            # Spread Balance Bar (when part of a 2-page spread)
            if is_packed_spread and partner_idx is not None:
                left_idx = active_idx if cur_side == "left" else partner_idx
                right_idx = partner_idx if cur_side == "left" else active_idx
                left_pg = tray_pages[left_idx]
                right_pg = tray_pages[right_idx]
                l_codes = ", ".join(str(b["section_meta"].get("section_code", "?")) for b in get_page_blocks(left_pg))
                r_codes = ", ".join(str(b["section_meta"].get("section_code", "?")) for b in get_page_blocks(right_pg))
                _, _, l_pct = estimate_page_fill_pct(left_pg)
                _, _, r_pct = estimate_page_fill_pct(right_pg)

                sb_c1, sb_c2 = st.columns([2.6, 1.0])
                with sb_c1:
                    render_clean_html(
                        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 0.42rem 0.70rem; font-size: 0.80rem; color: #334155;">'
                        f'<b>2-Page Spread Balance:</b> Page {left_idx + 1} (Left): <b>Sec {l_codes}</b> ({l_pct}%) &nbsp;|&nbsp; '
                        f'Page {right_idx + 1} (Right): <b>Sec {r_codes}</b> ({r_pct}%)'
                        f'</div>'
                    )
                with sb_c2:
                    if st.button("Auto-Balance Spread", key=f"btn_autobal_{active_idx}", use_container_width=True, help="Automatically rebalance subsections across Page 1 and Page 2 by estimated length."):
                        _clear_editor_widget_states()
                        combined = get_page_blocks(left_pg) + get_page_blocks(right_pg)
                        repacked = auto_pack_major_section_spread(
                            blocks=combined,
                            spread_id=left_pg.get("spread_id", ""),
                            major_key=left_pg.get("major_section", ""),
                        )
                        if len(repacked) == 2:
                            tray_pages[left_idx]["blocks"] = repacked[0]["blocks"]
                            tray_pages[right_idx]["blocks"] = repacked[1]["blocks"]
                            st.session_state["active_block_idx"] = 0
                        st.rerun()

            # ── Subsection Block Selector Strip (for this page) ──
            blk_strip_cols = st.columns(len(active_blocks) + 1)
            for b_i, blk in enumerate(active_blocks):
                with blk_strip_cols[b_i]:
                    b_sec = str(blk["section_meta"].get("section_code", "?"))
                    b_tile = get_tile_by_code(blk.get("strategy_code", ""))
                    b_sname = b_tile["name"] if b_tile else blk.get("strategy_code", "")
                    is_b_active = (b_i == active_block_idx)
                    btn_type = "primary" if is_b_active else "secondary"
                    scaf_dot = " [Scaf]" if blk.get("is_scaffolded") else ""
                    if st.button(
                        f"Sec {b_sec}: {b_sname}{scaf_dot}",
                        key=f"btn_sel_blk_{active_idx}_{b_i}",
                        type=btn_type,
                        use_container_width=True,
                    ):
                        st.session_state["active_block_idx"] = b_i
                        st.rerun()
            with blk_strip_cols[-1]:
                if st.button(
                    "+ Add Subsection",
                    key=f"btn_add_blk_{active_idx}",
                    use_container_width=True,
                    disabled=(len(active_blocks) >= 4),
                    help="Stack another subsection onto this page (up to 4).",
                ):
                    _clear_editor_widget_states()
                    used_codes = {str(b["section_meta"].get("section_code", "")) for b in active_blocks}
                    next_sec = next((s for s in ch_sections if str(s.get("section_code", "")) not in used_codes), ch_sections[0] if ch_sections else active_blocks[-1]["section_meta"])
                    sec_p = resolve_file_path(next_sec.get("md_file"))
                    sec_md = sec_p.read_text(encoding="utf-8") if sec_p.exists() else ""
                    active_blocks.append({
                        "section_meta": next_sec,
                        "strategy_type": "central_idea",
                        "strategy_code": "ci_01_subheading_gist",
                        "is_scaffolded": False,
                        "raw_passage_md": sec_md,
                        "cloze_density": "standard",
                        "selected_paragraphs": None,
                    })
                    active_p["page_mode"] = "packed"
                    st.session_state["active_block_idx"] = len(active_blocks) - 1
                    st.rerun()

            if active_blocks and 0 <= active_block_idx < len(active_blocks):
                cur_blk = active_blocks[active_block_idx]
                cur_b_sec_code = str(cur_blk["section_meta"].get("section_code", "?"))

                # Manual Move & Reorder Action Bar for selected subsection block
                mv_cols = st.columns([1.45, 0.85, 0.85, 0.95])
                with mv_cols[0]:
                    if is_packed_spread and partner_idx is not None:
                        can_move_partner = len(active_blocks) > 1
                        if cur_side == "left":
                            if st.button(
                                f"Move Sec {cur_b_sec_code} to Page {partner_idx + 1} →",
                                key=f"btn_mv_right_{active_idx}_{active_block_idx}",
                                disabled=not can_move_partner,
                                use_container_width=True,
                                help="Shift this subsection to the Right Page of the 2-page spread.",
                            ):
                                _clear_editor_widget_states()
                                moved = active_blocks.pop(active_block_idx)
                                partner_blks = get_page_blocks(tray_pages[partner_idx])
                                partner_blks.insert(0, moved)
                                tray_pages[partner_idx]["blocks"] = partner_blks
                                st.session_state["active_tray_idx"] = partner_idx
                                st.session_state["active_block_idx"] = 0
                                st.rerun()
                        else:
                            if st.button(
                                f"← Move Sec {cur_b_sec_code} to Page {partner_idx + 1}",
                                key=f"btn_mv_left_{active_idx}_{active_block_idx}",
                                disabled=not can_move_partner,
                                use_container_width=True,
                                help="Shift this subsection to the Left Page of the 2-page spread.",
                            ):
                                _clear_editor_widget_states()
                                moved = active_blocks.pop(active_block_idx)
                                partner_blks = get_page_blocks(tray_pages[partner_idx])
                                partner_blks.append(moved)
                                tray_pages[partner_idx]["blocks"] = partner_blks
                                st.session_state["active_tray_idx"] = partner_idx
                                st.session_state["active_block_idx"] = len(partner_blks) - 1
                                st.rerun()
                with mv_cols[1]:
                    if st.button(
                        "Move Up ↑",
                        key=f"btn_blk_up_{active_idx}_{active_block_idx}",
                        disabled=(active_block_idx == 0),
                        use_container_width=True,
                    ):
                        _clear_editor_widget_states()
                        active_blocks[active_block_idx - 1], active_blocks[active_block_idx] = (
                            active_blocks[active_block_idx],
                            active_blocks[active_block_idx - 1],
                        )
                        st.session_state["active_block_idx"] = active_block_idx - 1
                        st.rerun()
                with mv_cols[2]:
                    if st.button(
                        "Move Down ↓",
                        key=f"btn_blk_dn_{active_idx}_{active_block_idx}",
                        disabled=(active_block_idx >= len(active_blocks) - 1),
                        use_container_width=True,
                    ):
                        _clear_editor_widget_states()
                        active_blocks[active_block_idx + 1], active_blocks[active_block_idx] = (
                            active_blocks[active_block_idx],
                            active_blocks[active_block_idx + 1],
                        )
                        st.session_state["active_block_idx"] = active_block_idx + 1
                        st.rerun()
                with mv_cols[3]:
                    if st.button(
                        "Remove Block",
                        key=f"btn_blk_rm_{active_idx}_{active_block_idx}",
                        disabled=(len(active_blocks) <= 1),
                        use_container_width=True,
                    ):
                        _clear_editor_widget_states()
                        active_blocks.pop(active_block_idx)
                        st.session_state["active_block_idx"] = max(0, active_block_idx - 1)
                        st.rerun()

                # ── Compact Top Bar: Chapter, Subsection & Scaffolded Toggle for Active Block ──
                ed_c1, ed_c2, ed_c3 = st.columns([1.15, 1.35, 1.0])

                def _on_blk_ch_change(p_i: int, b_i: int):
                    ch_num = st.session_state.get(f"ed_blk_ch_{p_i}_{b_i}")
                    if ch_num in chapters_map and chapters_map[ch_num]["sections"]:
                        first_s = chapters_map[ch_num]["sections"][0]
                        blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                        if 0 <= b_i < len(blks):
                            blks[b_i]["section_meta"] = first_s
                            sp = resolve_file_path(first_s.get("md_file"))
                            blks[b_i]["raw_passage_md"] = sp.read_text(encoding="utf-8") if sp.exists() else ""
                            st.session_state[f"ed_blk_sec_{p_i}_{b_i}"] = first_s
                            st.session_state.pop("cached_modular_result", None)

                def _on_blk_sec_change(p_i: int, b_i: int):
                    sec_o = st.session_state.get(f"ed_blk_sec_{p_i}_{b_i}")
                    blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                    if sec_o and 0 <= b_i < len(blks):
                        blks[b_i]["section_meta"] = sec_o
                        sp = resolve_file_path(sec_o.get("md_file"))
                        blks[b_i]["raw_passage_md"] = sp.read_text(encoding="utf-8") if sp.exists() else ""
                        st.session_state.pop("cached_modular_result", None)

                def _on_blk_scaf_change(p_i: int, b_i: int):
                    sc = bool(st.session_state.get(f"ed_blk_scaf_{p_i}_{b_i}", False))
                    blks = get_page_blocks(st.session_state["tray_pages"][p_i])
                    if 0 <= b_i < len(blks):
                        blks[b_i]["is_scaffolded"] = sc
                        st.session_state.pop("cached_modular_result", None)

                with ed_c1:
                    cur_blk_ch = cur_blk["section_meta"].get("chapter_num", selected_ch_num)
                    ch_choice = st.selectbox(
                        "Chapter:",
                        options=sorted_chapter_nums,
                        index=sorted_chapter_nums.index(cur_blk_ch) if cur_blk_ch in sorted_chapter_nums else 0,
                        format_func=lambda n: f"Chapter {n:02d}: Declaration of Independence (Primary Source)" if (n == 18 or "Declaration" in chapters_map[n]['chapter_title']) else f"Chapter {n:02d}: {chapters_map[n]['chapter_title']}",
                        key=f"ed_blk_ch_{active_idx}_{active_block_idx}",
                        on_change=_on_blk_ch_change,
                        args=(active_idx, active_block_idx),
                    )
                with ed_c2:
                    avail_secs = chapters_map[ch_choice]["sections"]
                    cur_sec_code = str(cur_blk["section_meta"].get("section_code", ""))
                    sec_indices = [str(s["section_code"]) for s in avail_secs]
                    sec_default_idx = sec_indices.index(cur_sec_code) if cur_sec_code in sec_indices else 0

                    sec_choice = st.selectbox(
                        "Subsection:",
                        options=avail_secs,
                        index=sec_default_idx,
                        format_func=lambda s: f"Sec. {s['section_code']}: {s['title']} (pp. {s['printed_pages']})",
                        key=f"ed_blk_sec_{active_idx}_{active_block_idx}",
                        on_change=_on_blk_sec_change,
                        args=(active_idx, active_block_idx),
                    )
                    cur_blk["section_meta"] = sec_choice
                    sec_p = resolve_file_path(sec_choice.get("md_file"))
                    cur_blk["raw_passage_md"] = sec_p.read_text(encoding="utf-8") if sec_p.exists() else ""

                with ed_c3:
                    st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
                    scaf_checked = st.checkbox(
                        "Scaffolded Support Edition",
                        value=cur_blk.get("is_scaffolded", False),
                        key=f"ed_blk_scaf_{active_idx}_{active_block_idx}",
                        on_change=_on_blk_scaf_change,
                        args=(active_idx, active_block_idx),
                        help="Adds sentence starters, word banks, and paragraph frames for this subsection block.",
                    )
                    cur_blk["is_scaffolded"] = scaf_checked

                sel_strat = cur_blk.get("strategy_code", "ci_01_subheading_gist")
                is_doi_ed = (ch_choice == 18 or str(sec_choice.get("section_code", "")).upper() == "DOI")
                is_packed_slot = (len(active_blocks) >= 2 or active_p.get("page_mode") == "packed")

                if sel_strat == "read_06_whole_section_cloze":
                    if is_packed_slot:
                        st.info("Half-Page CLOZE Mode active: automatically selects core textbook paragraphs (~7–10 key blanks) so this subsection fits cleanly on the 2-page spread.")
                    else:
                        if is_doi_ed:
                            cur_doi_ed = cur_blk.get("selected_paragraphs") or [1, 2]
                            is_es_ed = (st.session_state.get("handout_language") == "es")
                            opt_dict_ed = {item[0]: item for item in (DOI_PARAGRAPH_OPTIONS_ES if is_es_ed else DOI_PARAGRAPH_OPTIONS)}
                            def format_doi_ed(num: int) -> str:
                                item = opt_dict_ed.get(num)
                                return f"{item[1]} — \"{item[2][:50]}...\"" if item else f"¶{num}"
                            doi_ed_sel = st.multiselect(
                                "Selected Declaration Paragraphs to Include (1–3 = 1 page, 4+ = 2 pages):" if not is_es_ed else "Párrafos seleccionados de la Declaración (1–3 = 1 pág., 4+ = 2 págs.):",
                                options=list(range(1, 33)),
                                default=cur_doi_ed,
                                format_func=format_doi_ed,
                                key=f"ed_blk_doi_paras_{active_idx}_{active_block_idx}",
                            )
                            cur_blk["selected_paragraphs"] = sorted(doi_ed_sel) if doi_ed_sel else [1, 2]

                        cur_density = cur_blk.get("cloze_density", "standard")
                        is_doi_ed_short = is_doi_ed and len(cur_blk.get("selected_paragraphs") or [1, 2]) <= 3
                        if not is_doi_ed_short:
                            ed_density_opts = ["Standard (20 Blanks)", "Intensive (40 Blanks)"]
                            ed_sel_density = st.radio(
                                "CLOZE Blank Density:",
                                options=ed_density_opts,
                                index=0 if cur_density == "standard" else 1,
                                horizontal=True,
                                key=f"ed_blk_cloze_density_{active_idx}_{active_block_idx}",
                            )
                            cur_blk["cloze_density"] = "intensive" if "Intensive" in ed_sel_density else "standard"
                        else:
                            cur_blk["cloze_density"] = "standard"

                st.markdown("<hr style='margin: 0.55rem 0 0.65rem 0; border: none; border-top: 1px solid #e2e8f0;'/>", unsafe_allow_html=True)

                # ── Visual Strategy Gallery Picker for Selected Subsection Block ──
                st.markdown(f"##### Choose Strategy for Sec. {sec_choice['section_code']} (Page {active_idx + 1})")
                pkt_cat_filter = st.radio(
                    "Filter Strategies by Category:",
                    options=[
                        f"All Strategies ({len(ALL_STRATEGY_TILES)})",
                        "Central Idea (4)",
                        "Anti-Copycat (3)",
                        "Active Reading (7)",
                        "Critical Thinking (4)",
                        "The Writing Revolution (4)",
                        "Vocabulary & Assessment (2)",
                    ],
                    horizontal=True,
                    key="pkt_gal_cat_filter",
                    label_visibility="collapsed",
                )
                pkt_filtered_tiles = _filter_strategy_tiles_by_category(pkt_cat_filter)
                _render_packet_strategy_gallery(
                    tiles_list=pkt_filtered_tiles,
                    active_code=sel_strat,
                    page_idx=active_idx,
                    block_idx=active_block_idx,
                    key_prefix="pkt",
                )

    # ── Step 3: Packet-Level Options (Cover & Footer) ──
    def _sync_cover_toggle():
        st.session_state["pkt_include_cover"] = bool(st.session_state.get("include_cover_toggle", False))
        st.session_state.pop("cached_modular_result", None)

    def _sync_cover_style():
        st.session_state["pkt_cover_style"] = st.session_state.get("cover_style_select", "central_idea_tracker")
        st.session_state.pop("cached_modular_result", None)

    def _sync_footer_style():
        st.session_state["pkt_footer_style"] = st.session_state.get("footer_style_select", "gb_01_points_stamp")
        st.session_state.pop("cached_modular_result", None)

    with st.expander("Packet-Level Options: Cover Page & Footer Style (Optional)", expanded=False):
        opt_c1, opt_c2 = st.columns(2)
        with opt_c1:
            include_cov = st.checkbox(
                "Include Front Cover Page (Cumulative Unit Study Guide)",
                key="include_cover_toggle",
                on_change=_sync_cover_toggle,
                help="When printed double-sided, the Front Cover sits on Sheet 1 Front so every 2-page spread opens facing left-to-right.",
            )
            st.session_state["pkt_include_cover"] = bool(include_cov)
            cover_style_opts = [
                ("Central Idea Study Guide Tracker (Recommended)", "central_idea_tracker"),
                ("Section Score & Stamp Table", "score_checklist"),
            ]
            cover_mode_choice = st.selectbox(
                "Cover Page Format:",
                options=[c[1] for c in cover_style_opts],
                format_func=lambda c: [x[0] for x in cover_style_opts if x[1] == c][0],
                key="cover_style_select",
                on_change=_sync_cover_style,
                disabled=not include_cov,
            )
            st.session_state["pkt_cover_style"] = cover_mode_choice
        with opt_c2:
            footer_opts = [
                ("Section Points Stamp Box (____/100)", "gb_01_points_stamp"),
                ("Blank Score Line (Score: _____)", "gb_02_blank_score"),
                ("Page Numbers Only", "none"),
            ]
            footer_mode_choice = st.selectbox(
                "Page Footer Style:",
                options=[f[1] for f in footer_opts],
                format_func=lambda f: [x[0] for x in footer_opts if x[1] == f][0],
                key="footer_style_select",
                on_change=_sync_footer_style,
            )
            st.session_state["pkt_footer_style"] = footer_mode_choice

    # ── Final Step Navigation Button ──
    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    if not tray_pages:
        st.warning("Your dynamic page tray is currently empty. Add at least 1 page above to review and export.")
    else:
        if st.button(
            "Final Step: Review & Export Packet →",
            key="btn_goto_packet_export",
            type="primary",
            use_container_width=True,
            help="Proceed to final packet review, page-by-page inspector, and PDF / Google Drive exports.",
        ):
            st.session_state["nav_view"] = "packet_export"
            st.session_state["export_preview_idx"] = 0
            st.rerun()

    if preview_modal_target is not None:
        show_page_preview_modal(*preview_modal_target)


# ─────────────────────────────────────────────────────────────────────────────
# 3B. PATH A (PART 2): FINAL STEP - REVIEW & EXPORT SCREEN
# ─────────────────────────────────────────────────────────────────────────────

elif st.session_state["nav_view"] == "packet_export":

    # Guard: Ensure tray_pages exists
    if "tray_pages" not in st.session_state or not st.session_state["tray_pages"]:
        st.warning("No pages found in your packet. Returning to Packet Editor...")
        st.session_state["nav_view"] = "packet"
        st.rerun()

    tray_pages = st.session_state["tray_pages"]

    # Breadcrumb Header
    b_col1, b_col2, b_col_lang, b_col3, b_col4 = st.columns([1.15, 2.1, 1.25, 0.72, 0.72])
    with b_col1:
        if st.button("← Back to Packet Editor", use_container_width=True, key="btn_back_packet_export"):
            st.session_state["nav_view"] = "packet"
            st.rerun()
    with b_col2:
        render_clean_html(
            f"""
            <div style="display: flex; align-items: center; min-height: 38px; overflow: hidden;">
                <span class="badge-pill" style="font-size: 0.82rem; padding: 0.28rem 0.65rem; margin-right: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; box-sizing: border-box;">
                    <b>Final Step:</b> Review & Export Packet &bull; Chapter {selected_ch_num:02d} ({len(tray_pages)} Content Pages)
                </span>
            </div>
            """
        )
    with b_col_lang:
        render_language_radio("Handout Language", key="export_lang_toggle", label_visibility="collapsed")
    with b_col3:
        with st.popover("Context"):
            st.markdown(f"**Curriculum Unit:** {display_unit}")
            st.markdown(f"**Essential Question:** *\"{eq_text}\"*")
            st.markdown(f"**Google Drive Folder:** `{ROOT_FOLDER_NAME}`")
    with b_col4:
        if st.button("Log Out", key="packet_export_logout_btn", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

    # Real-Time Packet Compilation (uses persistent non-widget keys so navigating pages never drops Cover/Footer state)
    include_cov = bool(st.session_state.get("pkt_include_cover", False))
    cov_mode = st.session_state.get("pkt_cover_style", "central_idea_tracker")
    foot_mode = st.session_state.get("pkt_footer_style", "gb_01_points_stamp")

    # Cache compiled packet bundle so navigating between pages in the inspector is instant
    cur_lang = st.session_state.get("handout_language", "en")
    pkt_sig = [
        (
            p.get("page_mode", "standalone"),
            p.get("spread_side", "left"),
            tuple(
                (
                    b.get("section_meta", {}).get("chapter_num"),
                    b.get("section_meta", {}).get("section_code"),
                    b.get("strategy_code"),
                    bool(b.get("is_scaffolded", False)),
                    b.get("cloze_density", "standard"),
                    tuple(b.get("selected_paragraphs") or []),
                )
                for b in get_page_blocks(p)
            ),
        )
        for p in tray_pages
    ]
    pkt_cache_key = f"{pkt_sig}_{include_cov}_{cov_mode}_{foot_mode}_{cur_lang}"
    if "cached_modular_result" not in st.session_state or st.session_state.get("cached_pkt_key") != pkt_cache_key:
        with st.spinner("Compiling modular packet and rendering letter-size vector PDFs..."):
            modular_result = build_custom_modular_packet(
                pages_config=tray_pages,
                include_cover=include_cov,
                cover_mode=cov_mode,
                footer_mode=foot_mode,
                lang=cur_lang,
            )
            st.session_state["cached_modular_result"] = modular_result
            st.session_state["cached_pkt_key"] = pkt_cache_key
    else:
        modular_result = st.session_state["cached_modular_result"]

    base_name = modular_result["base_filename"]
    student_pdf = modular_result["student_pdf_bytes"]
    teacher_pdf = modular_result["teacher_pdf_bytes"]
    bundle_zip = modular_result["bundle_zip_bytes"]
    total_pkt_pages = modular_result["total_pages"]
    student_pages_md = modular_result.get("student_pages_md", [])
    teacher_pages_md = modular_result.get("teacher_pages_md", [])
    page_summaries = modular_result.get("page_summaries", [])
    has_cover = modular_result.get("has_cover", False)

    # Step 3: Print, Download & Google Drive Export
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    st.markdown("#### Step 3: Print, Download & Google Drive Export")
    st.caption("Download letter-size vector PDFs or synchronize both copies directly to Google Drive:")

    if student_pdf and teacher_pdf and bundle_zip:
        dl_c1, dl_c2, dl_c3, dl_c4 = st.columns([1.5, 1.2, 1.2, 1.6])

        with dl_c1:
            st.download_button(
                "Download Complete Bundle (.zip)",
                data=bundle_zip,
                file_name=f"{base_name}_Complete_Bundle.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
                help="Contains both the Student Packet PDF and the matching Teacher Answer Key PDF in a single file.",
            )

        with dl_c2:
            st.download_button(
                "Download Student PDF",
                data=student_pdf,
                file_name=f"{base_name}_Student.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        with dl_c3:
            st.download_button(
                "Download Teacher Key PDF",
                data=teacher_pdf,
                file_name=f"{base_name}_Teacher_Key.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        with dl_c4:
            if st.button("Save Both to Google Drive (PDFs)", use_container_width=True, key="btn_gdrive_packet"):
                with st.spinner("Connecting to Google Drive and uploading packet bundle..."):
                    try:
                        drive_service = get_gdrive_service()
                        if not drive_service:
                            st.error("Google Drive API service could not be initialized. Please check credentials or token.")
                        else:
                            is_single = modular_result["is_single_section"]
                            p_ch_num = modular_result["primary_chapter_num"]
                            p_ch_title = modular_result["primary_chapter_title"]
                            p_sec_code = modular_result["primary_section_code"]
                            p_sec_title = modular_result["primary_section_title"]

                            all_tray_ch_nums = {
                                b.get("section_meta", {}).get("chapter_num")
                                for p in tray_pages
                                for b in get_page_blocks(p)
                            }
                            if is_single:
                                target_f_id, target_f_path, _ = get_target_section_folder(
                                    drive_service,
                                    chapter_num=p_ch_num,
                                    chapter_title=p_ch_title,
                                    section_code=p_sec_code,
                                    section_title=p_sec_title,
                                )
                            elif len(all_tray_ch_nums) == 1:
                                target_f_id, target_f_path, _ = get_target_multi_section_folder(
                                    drive_service,
                                    chapter_num=p_ch_num,
                                    chapter_title=p_ch_title,
                                )
                            else:
                                target_f_id, target_f_path, _ = get_target_custom_units_folder(drive_service)

                            upload_res = upload_packet_bundle_to_google_drive(
                                service=drive_service,
                                student_pdf_bytes=student_pdf,
                                student_filename=f"{base_name}_Student.pdf",
                                teacher_pdf_bytes=teacher_pdf,
                                teacher_filename=f"{base_name}_Teacher_Answer_Key.pdf",
                                parent_folder_id=target_f_id,
                                folder_path_display=target_f_path,
                            )

                            s_link = upload_res["student"]["link"]
                            t_link = upload_res["teacher"]["link"]
                            st.success(
                                f"**Uploaded successfully to Google Drive!**\n\n"
                                f"- Destination Folder: `{target_f_path}`\n"
                                f"- Student Packet: [View PDF in Google Drive]({s_link})\n"
                                f"- Teacher Answer Key: [View PDF in Google Drive]({t_link})"
                            )
                    except Exception as ex:
                        logger.error(f"Google Drive upload error: {ex}", exc_info=True)
                        st.error(f"Google Drive synchronization encountered an issue: {ex}")
    else:
        st.info("PDF compilation is initializing. You can review the complete interactive previews below immediately or print directly via your browser (Ctrl+P / Cmd+P).")

    # Quick Save Packet Draft bar on Review & Export screen
    exp_default_name = st.session_state.get("active_draft_name") or f"{base_name.replace('_', ' ')}"
    if "pkt_export_draft_name_input" not in st.session_state:
        st.session_state["pkt_export_draft_name_input"] = exp_default_name
    exp_sv_c1, exp_sv_c2, exp_sv_c3 = st.columns([2.2, 1.0, 1.0])
    with exp_sv_c1:
        exp_draft_name = st.text_input(
            "Save Packet Draft Name:",
            key="pkt_export_draft_name_input",
            placeholder="Name this packet draft to resume later...",
            label_visibility="collapsed",
        )
    with exp_sv_c2:
        if st.button("Save Packet Draft", key="btn_save_draft_from_export", use_container_width=True, help="Save all page and strategy selections so you can reopen and edit this packet later."):
            with st.spinner("Saving packet draft to Google Drive..."):
                sv_res = _save_active_packet_draft(exp_draft_name, save_as_new=False)
            if sv_res.get("saved_drive"):
                st.success(f"Saved draft '{sv_res['draft']['name']}' to Google Drive (`{ROOT_FOLDER_NAME}/_Saved Packet Drafts`).")
            elif sv_res.get("saved_local"):
                st.info(f"Saved draft '{sv_res['draft']['name']}' locally.")
            else:
                st.error("Could not save draft right now.")
    with exp_sv_c3:
        exp_draft_json = json.dumps(
            serialize_packet_draft(
                name=exp_draft_name.strip() or exp_default_name,
                tray_pages=tray_pages,
                chapter_num=st.session_state.get("selected_ch_num", selected_ch_num),
                packet_scope=st.session_state.get("pkt_scope_choice", "Major Section Spread (2 Pages)"),
                selected_major_key=st.session_state.get("selected_major_key", "1"),
                handout_language=cur_lang,
                include_cover=include_cov,
                cover_style=cov_mode,
                footer_style=foot_mode,
                draft_id=st.session_state.get("active_draft_id") or None,
            ),
            indent=2,
            ensure_ascii=False,
        )
        st.download_button(
            "Download Draft (.json)",
            data=exp_draft_json.encode("utf-8"),
            file_name=f"{base_name}_Draft.json",
            mime="application/json",
            use_container_width=True,
        )

    # Horizontal Page Inspector Expander
    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    insp_pages_count = len(student_pages_md)
    raw_prev_idx = st.session_state.get("export_preview_idx", 0)
    if not isinstance(raw_prev_idx, int) or raw_prev_idx < 0:
        raw_prev_idx = 0
    preview_idx = min(raw_prev_idx, max(0, insp_pages_count - 1))
    st.session_state["export_preview_idx"] = preview_idx

    with st.expander(f"Complete Packet Page-by-Page Inspector ({insp_pages_count} Pages)", expanded=True):
        # Build metadata labels for every page once
        insp_tile_meta = []
        for i in range(insp_pages_count):
            if i < len(page_summaries):
                ps = page_summaries[i]
                insp_tile_meta.append((ps.get("title", f"Page {i + 1}"), ps.get("subtitle", "")))
            elif has_cover and i == 0:
                insp_tile_meta.append(("Cover Page", "Packet Cover"))
            else:
                insp_tile_meta.append((f"Page {i + 1}", "Handout Page"))

        # Top Pinned Navigation Bar (Always visible even on 20+ page packets)
        insp_nav_c1, insp_nav_c2, insp_nav_c3 = st.columns([1.0, 3.2, 1.0])
        with insp_nav_c1:
            if st.button("← Previous", key="btn_prev_page", disabled=(preview_idx == 0), use_container_width=True, help="Previous Page"):
                st.session_state["export_preview_idx"] = preview_idx - 1
                st.rerun()
        with insp_nav_c2:
            def on_insp_jump_change():
                val = st.session_state.get("insp_page_jump_select")
                if isinstance(val, int) and 0 <= val < insp_pages_count:
                    st.session_state["export_preview_idx"] = val

            st.session_state["insp_page_jump_select"] = preview_idx
            st.selectbox(
                "Jump to Page:",
                options=list(range(insp_pages_count)),
                format_func=lambda idx: f"{insp_tile_meta[idx][0]} — {insp_tile_meta[idx][1]} ({idx + 1}/{insp_pages_count})",
                key="insp_page_jump_select",
                on_change=on_insp_jump_change,
                label_visibility="collapsed",
            )
        with insp_nav_c3:
            if st.button("Next →", key="btn_next_page", disabled=(preview_idx == insp_pages_count - 1), use_container_width=True, help="Next Page"):
                st.session_state["export_preview_idx"] = preview_idx + 1
                st.rerun()

        # Horizontally Scrollable Page Tiles Strip (Fixed 158px width per card)
        tile_cols = st.columns(insp_pages_count)
        for i in range(insp_pages_count):
            with tile_cols[i]:
                is_active = (i == preview_idx)
                active_cls = "inspector-tile-active" if is_active else "inspector-tile-inactive"
                tile_title, tile_sub = insp_tile_meta[i]

                render_clean_html(
                    f"""
                    <div class="inspector-tile {active_cls}">
                        <div style="font-size: 0.78rem; font-weight: 700; color: {'#1e3a8a' if is_active else '#0f172a'}; width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                            {tile_title}
                        </div>
                        <div style="font-size: 0.70rem; color: #475569; width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px;">
                            {tile_sub}
                        </div>
                        <div style="font-size: 0.65rem; color: {'#2563eb' if is_active else '#94a3b8'}; font-weight: 600; margin-top: 3px; white-space: nowrap;">
                            {'Viewing' if is_active else 'Click to View'}
                        </div>
                    </div>
                    """
                )
                if st.button(f"View Page {i+1}", key=f"btn_insp_page_{i}", use_container_width=True):
                    st.session_state["export_preview_idx"] = i
                    st.rerun()

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        # Render selected page
        std_page_md = student_pages_md[preview_idx] if preview_idx < len(student_pages_md) else ""
        tch_page_md = teacher_pages_md[preview_idx] if preview_idx < len(teacher_pages_md) else ""

        std_page_html = format_booklet_for_web(std_page_md)
        tch_page_html = format_booklet_for_web(tch_page_md)

        if has_cover and preview_idx == 0:
            tab_title_std = "Student Cover Page"
            tab_title_tch = "Teacher Packet Cover"
        else:
            ps_cur = page_summaries[preview_idx] if preview_idx < len(page_summaries) else {}
            edition_lbl = "Includes Scaffolded" if ps_cur.get("is_scaffolded") else "Standard Edition"
            tab_title_std = f"Student Handout ({edition_lbl})"
            tab_title_tch = "Teacher Answer Key & Exemplar"

        preview_tab1, preview_tab2 = st.tabs([tab_title_std, tab_title_tch])
        with preview_tab1:
            st.markdown(std_page_html, unsafe_allow_html=True)
        with preview_tab2:
            st.markdown(tch_page_html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# 4. PATH B: STANDALONE STRATEGY WORKSHEET GALLERY
# ─────────────────────────────────────────────────────────────────────────────

elif st.session_state["nav_view"] == "gallery":

    # ── Tier 1: Single-Row Universal Navigation & Scope Bar (~38px) ──
    nav_c1, nav_c2, nav_c3, nav_lang, nav_c4, nav_c5 = st.columns([1.08, 1.05, 1.15, 1.55, 0.92, 0.85])
    with nav_c1:
        if st.button("<- Main Menu", use_container_width=True, key="btn_back_gallery"):
            st.session_state["nav_view"] = "home"
            st.session_state["gal_active_tile_code"] = None
            st.query_params["nav"] = "home"
            try:
                del st.query_params["strategy"]
            except Exception:
                pass
            st.rerun()

    with nav_c2:
        def on_gal_ch_change():
            val = st.session_state.get("gal_select_ch")
            if val is not None:
                st.session_state["selected_ch_num"] = val

        cur_ch = st.session_state["selected_ch_num"]
        cur_ch_idx = sorted_chapter_nums.index(cur_ch) if cur_ch in sorted_chapter_nums else 0
        gal_ch_num = st.selectbox(
            "Textbook Chapter:",
            options=sorted_chapter_nums,
            index=cur_ch_idx,
            format_func=lambda n: f"Chp {n:02d}: Declaration of Independence (Primary Source)" if (n == 18 or "Declaration" in chapters_map[n]['chapter_title']) else f"Chp {n:02d}: {chapters_map[n]['chapter_title']}",
            key="gal_select_ch",
            on_change=on_gal_ch_change,
            label_visibility="collapsed",
        )
        gal_ch_sections = chapters_map[gal_ch_num]["sections"]

    active_tile_code = st.session_state.get("gal_active_tile_code", None)
    st.query_params["nav"] = "gallery"
    st.query_params["ch"] = str(gal_ch_num)
    if active_tile_code:
        st.query_params["strategy"] = active_tile_code
    else:
        try:
            del st.query_params["strategy"]
        except Exception:
            pass

    with nav_c3:
        if active_tile_code == "ro_02_multi_section_cause_effect":
            avail_secs = gal_ch_sections

            # Ensure session state initialization for checkboxes
            # Default to first 2 sections if not yet initialized for this chapter
            for idx, s in enumerate(avail_secs):
                cb_key = f"cb_ms_{gal_ch_num}_{s['section_code']}"
                if cb_key not in st.session_state:
                    st.session_state[cb_key] = (idx < 2)

            # Determine which sections are currently checked
            checked_secs = [
                s for s in avail_secs
                if st.session_state.get(f"cb_ms_{gal_ch_num}_{s['section_code']}", False)
            ]
            num_checked = len(checked_secs)

            # Enforce 2-3 section constraints for the handout builder
            if num_checked >= 2:
                gal_selected_secs = checked_secs[:3]
            elif num_checked == 1:
                # Add one adjacent section as fallback so handout generation never fails
                other_secs = [s for s in avail_secs if s != checked_secs[0]]
                gal_selected_secs = [checked_secs[0]] + (other_secs[:1] if other_secs else [])
            else:
                gal_selected_secs = avail_secs[:2] if len(avail_secs) >= 2 else avail_secs

            gal_selected_sec = gal_selected_secs[0]

            # Label on Tier 1 navbar button: Shortened section numbers (e.g. "Sec. 1.1, 1.2")
            codes_str = ", ".join([str(s["section_code"]) for s in gal_selected_secs])
            pop_label = f"Sec. {codes_str}"

            with st.popover(pop_label, use_container_width=True):
                st.markdown(
                    f"""
                    <div style="font-weight: 700; font-size: 0.92rem; color: #0f172a; margin-bottom: 0.15rem;">
                        🔗 Multi-Section Cause & Effect Spreads
                    </div>
                    <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.65rem;">
                        Check 2 or 3 chronological section spreads from Chapter {gal_ch_num:02d} to synthesize historical causes and effects (4–6 rows total):
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Quick presets
                if len(avail_secs) >= 2:
                    st.markdown(
                        "<div style='font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>Quick Presets:</div>",
                        unsafe_allow_html=True,
                    )
                    p_c1, p_c2, p_c3 = st.columns(3)
                    with p_c1:
                        if st.button(f"First 2 ({avail_secs[0]['section_code']} + {avail_secs[1]['section_code']})", key=f"btn_p1_{gal_ch_num}", use_container_width=True):
                            for s in avail_secs:
                                st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [avail_secs[0]["section_code"], avail_secs[1]["section_code"]])
                            st.rerun()
                    with p_c2:
                        if len(avail_secs) >= 3:
                            if st.button(f"Next 2 ({avail_secs[1]['section_code']} + {avail_secs[2]['section_code']})", key=f"btn_p2_{gal_ch_num}", use_container_width=True):
                                for s in avail_secs:
                                    st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [avail_secs[1]["section_code"], avail_secs[2]["section_code"]])
                                st.rerun()
                    with p_c3:
                        if len(avail_secs) >= 3:
                            if st.button("All 3 Spreads", key=f"btn_p3_{gal_ch_num}", use_container_width=True):
                                for s in avail_secs:
                                    st.session_state[f"cb_ms_{gal_ch_num}_{s['section_code']}"] = (s["section_code"] in [s["section_code"] for s in avail_secs[:3]])
                                st.rerun()

                    st.markdown("<hr style='margin: 0.50rem 0; border: none; border-top: 1px solid #e2e8f0;'/>", unsafe_allow_html=True)

                st.markdown(
                    "<div style='font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>Chapter Sections:</div>",
                    unsafe_allow_html=True,
                )

                for s in avail_secs:
                    s_code = s["section_code"]
                    cb_key = f"cb_ms_{gal_ch_num}_{s_code}"
                    is_cur = st.session_state.get(cb_key, False)
                    # When 3 sections are already checked, disable remaining unchecked boxes to protect 1-page budget
                    is_dis = (not is_cur and num_checked >= 3)
                    st.checkbox(
                        f"Sec. {s_code}: {s['title']} (pp. {s['printed_pages']})",
                        key=cb_key,
                        disabled=is_dis,
                    )

                if num_checked >= 3:
                    st.caption("ℹ️ Maximum 3 sections selected to maintain a clean single-page handout layout.")
                elif num_checked < 2:
                    st.warning("⚠️ Please check at least 2 sections for the multi-section cause & effect worksheet.")
        elif gal_ch_num == 18 or str(gal_ch_sections[0].get("section_code", "")).upper() == "DOI":
            gal_selected_sec = gal_ch_sections[0]
            gal_selected_secs = [gal_selected_sec]
            doi_sel_cur = st.session_state.get("doi_selected_paras", [1, 2])
            doi_pop_label = f"¶ DOI ({len(doi_sel_cur)} paras)" if active_tile_code == "read_06_whole_section_cloze" else "Sec. DOI (Primary Source)"
            with st.popover(doi_pop_label, use_container_width=True):
                st.markdown(
                    """
                    <div style="font-weight: 700; font-size: 0.92rem; color: #0f172a; margin-bottom: 0.15rem;">
                        📜 Declaration of Independence
                    </div>
                    <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 0.65rem;">
                        Textbook pages R4–R7 (Citizenship Handbook) • 32 authentic paragraphs.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if active_tile_code == "read_06_whole_section_cloze":
                    st.caption(f"Currently selected: {len(doi_sel_cur)} paragraphs ({'1-page layout' if len(doi_sel_cur) <= 3 else '2-page spread'}). Configure paragraphs using the interactive selector card below.")
                else:
                    st.caption("Primary Source Document: The Declaration of Independence.")
        else:
            gal_selected_sec = st.selectbox(
                "Section Spread to Practice:",
                options=gal_ch_sections,
                format_func=lambda s: f"Sec. {s['section_code']}: {s['title']} (pp. {s['printed_pages']})",
                key=f"gal_select_sec_{gal_ch_num}",
                label_visibility="collapsed",
            )
            gal_selected_secs = [gal_selected_sec]

    with nav_lang:
        st.markdown("<div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 2px;'>Language</div>", unsafe_allow_html=True)
        render_language_radio("Handout Language", key="gal_lang_toggle", label_visibility="collapsed")

    with nav_c4:
        with st.popover("Context", use_container_width=True):
            st.markdown(f"**Curriculum Unit:** {display_unit}")
            st.markdown(f"**Essential Question:** *\"{eq_text}\"*")
            st.markdown(f"**Google Drive Folder:** `{ROOT_FOLDER_NAME}`")
            caption_text = "Primary Source Document: The Declaration of Independence (32 Paragraphs)." if "Primary Source" in chapters_map[gal_ch_num]['chapter_title'] else f"{len(gal_ch_sections)} section spreads in Chapter {gal_ch_num:02d}."
            st.caption(caption_text)

    with nav_c5:
        if st.button("Log Out", key="gal_logout_btn", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

    gal_sec_code = str(gal_selected_sec["section_code"])
    gal_md_path = resolve_file_path(gal_selected_sec.get("md_file"))
    gal_raw_md = gal_md_path.read_text(encoding="utf-8") if gal_md_path.exists() else ""

    if not active_tile_code:
        # ── Step 2: All-in-One Visual Strategy Grid (Open Browsing Mode) ──
        st.markdown("<div style='font-size: 0.95rem; font-weight: 700; color: #0f172a; margin-bottom: 0.20rem;'>All-in-One Visual Strategy Grid — Choose a Worksheet Layout</div>", unsafe_allow_html=True)
        st.caption("Select any template card below to generate a focused 1-page worksheet and authentic student exemplar grounded in this section:")

        category_filter = st.radio(
            "Filter by Pedagogical Category:",
            options=[
                "All Strategies (24)",
                "Central Idea (4)",
                "Anti-Copycat (3)",
                "Active Reading (7)",
                "Critical Thinking (4)",
                "The Writing Revolution (4)",
                "Vocabulary & Assessment (2)",
            ],
            horizontal=True,
            key="gal_cat_filter_radio",
        )

        if "All" in category_filter:
            filtered_tiles = ALL_STRATEGY_TILES
        elif "Central Idea" in category_filter:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Central Idea"]
        elif "Anti-Copycat" in category_filter:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Anti-Copycat"]
        elif "Active Reading" in category_filter:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Active Reading"]
        elif "Critical Thinking" in category_filter:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Critical Thinking"]
        elif "Writing Revolution" in category_filter:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") in ["The Writing Revolution", "Writing (TWR)"]]
        else:
            filtered_tiles = [t for t in ALL_STRATEGY_TILES if t.get("category") in ["Vocabulary", "Assessment"]]

        _render_strategy_card_grid(
            tiles_list=filtered_tiles,
            active_code=None,
            key_prefix="open",
        )

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        st.info("Select any template card above to generate and preview your 1-page student worksheet, exemplar key, and PDF downloads.")

    else:
        # ── Strategy Selected: Action & Format Toolbar + Immediate Full-Sized Preview ──
        active_tile = get_tile_by_code(active_tile_code) or ALL_STRATEGY_TILES[0]
        cat_lookup = {
            "Central Idea": "central_idea",
            "Anti-Copycat": "anti_copycat",
            "Active Reading": "reading_organizer",
            "The Writing Revolution": "twr",
            "Writing (TWR)": "twr",
            "Critical Thinking": "critical_thinking",
            "Vocabulary": "vocab",
            "Assessment": "assessment",
        }
        active_cat_key = cat_lookup.get(active_tile["category"], "central_idea")

        # ── Compact Action & Format Toolbar (~40px) ──
        t_sub1, t_sub2, scaf_c, hs_c = st.columns([2.25, 0.68, 1.15, 1.65])
        with t_sub1:
            render_clean_html(
                f"""
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 6px; padding: 0.25rem 0.55rem; display: flex; align-items: center; justify-content: space-between; gap: 0.40rem; height: 38px; box-sizing: border-box; overflow: hidden;">
                    <span style="font-size: 0.84rem; font-weight: 700; color: #166534; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; flex: 1;">
                        {active_tile['name']}
                    </span>
                    <span class="badge-pill" style="font-size: 0.68rem; padding: 0.12rem 0.42rem; background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; margin: 0; white-space: nowrap; flex-shrink: 0;">{active_tile['category']}</span>
                </div>
                """
            )
        with t_sub2:
            if st.button("Change", key="btn_clear_active_tile", use_container_width=True, help="Switch to a different curriculum strategy layout"):
                st.session_state["gal_active_tile_code"] = None
                try:
                    del st.query_params["strategy"]
                except Exception:
                    pass
                st.rerun()
        with scaf_c:
            is_scaf_ws = st.checkbox(
                "Scaffolded Edition",
                value=st.session_state.get("gal_scaf_toggle", False),
                key="gal_scaf_toggle",
                help="Adds sentence starters, word banks, and structured fill-in-the-blanks for differentiated support.",
            )
        with hs_c:
            is_half_sheet = st.checkbox(
                "2-Up Half-Sheets (50% Paper)",
                value=st.session_state.get("gal_half_sheet_toggle", False),
                key="gal_half_sheet_toggle",
                help="Formats two identical compact worksheets onto a single 8.5x11 letter page separated by a dashed cut line to cut photocopy usage in half.",
            )

        # Multi-Section Connection Flow Banner (Visual Sequence Card)
        if active_tile_code == "ro_02_multi_section_cause_effect":
            ms_secs = gal_selected_secs[:3] if len(gal_selected_secs) >= 2 else (gal_ch_sections[:2] if len(gal_ch_sections) >= 2 else gal_selected_secs)
            pp_range = f"{ms_secs[0]['start_page']}–{ms_secs[-1]['end_page']}"
            step_cards = []
            for idx, sm in enumerate(ms_secs, start=1):
                role_label = "Cause / Starting Event" if idx == 1 else ("Effect / Escalation" if idx == 2 else "Final Culmination")
                step_cards.append(
                    f"""
                    <div style="background: #ffffff; border: 1.5px solid #bfdbfe; border-radius: 8px; padding: 0.50rem 0.75rem; flex: 1; min-width: 170px; box-shadow: 0 1px 3px rgba(30, 58, 138, 0.06);">
                        <div style="font-size: 0.68rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; color: #1e40af; margin-bottom: 2px;">
                            Step {idx}: {role_label}
                        </div>
                        <div style="font-size: 0.86rem; font-weight: 700; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                            Sec. {sm['section_code']}: {sm['title']}
                        </div>
                        <div style="font-size: 0.74rem; color: #64748b; font-weight: 500;">
                            pp. {sm['printed_pages']} • 2 Blue Subheadings
                        </div>
                    </div>
                    """
                )
            arrow_html = '<div style="color: #3b82f6; font-size: 1.25rem; font-weight: 800; padding: 0 0.35rem; display: flex; align-items: center; justify-content: center;">➔</div>'
            steps_html = arrow_html.join(step_cards)

            render_clean_html(
                f"""
                <div style="background: linear-gradient(135deg, #f0f9ff 0%, #f8fafc 100%); border: 1.5px solid #bae6fd; border-radius: 10px; padding: 0.70rem 1rem; margin-bottom: 0.85rem; box-shadow: 0 2px 4px rgba(15, 23, 42, 0.04);">
                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.55rem; flex-wrap: wrap; gap: 0.5rem;">
                        <div style="display: flex; align-items: center; gap: 0.40rem;">
                            <span style="font-size: 0.90rem; font-weight: 800; color: #0369a1;">🔗 Multi-Section Synthesis Flow</span>
                            <span class="badge-pill" style="font-size: 0.70rem; padding: 0.12rem 0.45rem; background: #e0f2fe; color: #0284c7; border: 1px solid #7dd3fc;">{len(ms_secs)}-Spread Connected Chain</span>
                        </div>
                        <div style="font-size: 0.78rem; color: #64748b; font-weight: 600;">
                            Textbook pp. {pp_range} • {len(ms_secs)*2} Historical Cause & Effect Rows • Use top-bar dropdown to modify spreads
                        </div>
                    </div>
                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 0.50rem; flex-wrap: wrap;">
                        {steps_html}
                    </div>
                </div>
                """
            )

        # Minimized Expander for Quick Layout Switching
        with st.expander(f"Quick-Switch Layout (Currently: {active_tile['name']})", expanded=False):
            min_cat_filter = st.radio(
                "Filter by Pedagogical Category:",
                options=[
                    "All Strategies (24)",
                    "Central Idea (4)",
                    "Anti-Copycat (3)",
                    "Active Reading (7)",
                    "Critical Thinking (4)",
                    "The Writing Revolution (4)",
                    "Vocabulary & Assessment (2)",
                ],
                horizontal=True,
                key="gal_cat_filter_radio_min",
            )

            if "All" in min_cat_filter:
                min_filtered = ALL_STRATEGY_TILES
            elif "Central Idea" in min_cat_filter:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Central Idea"]
            elif "Anti-Copycat" in min_cat_filter:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Anti-Copycat"]
            elif "Active Reading" in min_cat_filter:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Active Reading"]
            elif "Critical Thinking" in min_cat_filter:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") == "Critical Thinking"]
            elif "Writing Revolution" in min_cat_filter:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") in ["The Writing Revolution", "Writing (TWR)"]]
            else:
                min_filtered = [t for t in ALL_STRATEGY_TILES if t.get("category") in ["Vocabulary", "Assessment"]]

            _render_strategy_card_grid(
                tiles_list=min_filtered,
                active_code=active_tile_code,
                key_prefix="min",
            )

        # Check if Declaration of Independence CLOZE mode is active
        selected_doi_paras = None
        is_doi_mode = (gal_ch_num == 18 or str(gal_selected_sec.get("section_code", "")).upper() == "DOI")
        if is_doi_mode and active_tile_code == "read_06_whole_section_cloze":
            if "doi_selected_paras" not in st.session_state:
                st.session_state["doi_selected_paras"] = list(range(1, 33))

            with st.container(border=True):
                is_es_ui = (st.session_state.get("handout_language") == "es")
                header_title = "📜 Selección de párrafos: La Declaración de Independencia" if is_es_ui else "📜 Declaration of Independence Paragraph Selector"
                header_desc = (
                    "Selecciona los párrafos específicos que deseas incluir en la actividad CLOZE, o usa los preajustes rápidos a continuación. "
                    "Elige entre el modo estándar (20 espacios en blanco) o intensivo (40 espacios en blanco) en el selector de densidad."
                    if is_es_ui else
                    "Select specific paragraphs to include in this Whole-Section CLOZE reading activity, or use the quick lesson presets below. "
                    "Choose between Standard (20 Blanks) or Intensive (40 Blanks) in the density selector below."
                )

                st.markdown(
                    f"""
                    <div style="font-weight: 700; font-size: 1.0rem; color: #1e3a8a; margin-bottom: 0.25rem;">
                        {header_title}
                    </div>
                    <div style="font-size: 0.82rem; color: #475569; margin-bottom: 0.75rem; line-height: 1.4;">
                        {header_desc}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Quick presets
                preset_lbl = "Preajustes rápidos de lección:" if is_es_ui else "Quick Lesson Presets:"
                st.markdown(f"<div style='font-size: 0.74rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin-bottom: 0.35rem;'>{preset_lbl}</div>", unsafe_allow_html=True)
                p_c1, p_c2, p_c3, p_c4, p_c5 = st.columns(5)
                with p_c1:
                    btn_txt = "Fundamentos (¶1–¶2)" if is_es_ui else "Foundations (¶1–¶2)"
                    if st.button(btn_txt, key="btn_doi_p1", use_container_width=True, help="Preamble + Natural Rights"):
                        st.session_state["doi_selected_paras"] = [1, 2]
                        st.rerun()
                with p_c2:
                    btn_txt = "Impuestos y Tropas (¶15–¶19)" if is_es_ui else "Taxes & Troops (¶15–¶19)"
                    if st.button(btn_txt, key="btn_doi_p2", use_container_width=True, help="Quartering, Trade, Taxes, Jury"):
                        st.session_state["doi_selected_paras"] = [15, 16, 17, 18, 19]
                        st.rerun()
                with p_c3:
                    btn_txt = "Guerra y Mercenarios (¶24–¶27)" if is_es_ui else "War & Mercenaries (¶24–¶27)"
                    if st.button(btn_txt, key="btn_doi_p3", use_container_width=True, help="Warfare, Burned Towns, Foreign Mercenaries"):
                        st.session_state["doi_selected_paras"] = [24, 25, 26, 27]
                        st.rerun()
                with p_c4:
                    btn_txt = "Resolución final (¶30–¶32)" if is_es_ui else "Resolution (¶30–¶32)"
                    if st.button(btn_txt, key="btn_doi_p4", use_container_width=True, help="Redress, Separation, Pledge of Honor"):
                        st.session_state["doi_selected_paras"] = [30, 31, 32]
                        st.rerun()
                with p_c5:
                    btn_txt = "Todo el texto (¶1–¶32)" if is_es_ui else "All 32 Paragraphs"
                    if st.button(btn_txt, key="btn_doi_p5", use_container_width=True, help="Full Declaration Text"):
                        st.session_state["doi_selected_paras"] = list(range(1, 33))
                        st.rerun()

                cur_doi_sel = st.session_state.get("doi_selected_paras", list(range(1, 33)))
                opt_dict = {item[0]: item for item in (DOI_PARAGRAPH_OPTIONS_ES if is_es_ui else DOI_PARAGRAPH_OPTIONS)}

                def format_doi_option(num: int) -> str:
                    item = opt_dict.get(num)
                    if not item:
                        return f"¶{num}"
                    return f"{item[1]} — \"{item[2][:65]}...\""

                ms_label = "Párrafos seleccionados para la hoja:" if is_es_ui else "Selected Paragraphs to Include:"
                new_sel = st.multiselect(
                    ms_label,
                    options=list(range(1, 33)),
                    default=cur_doi_sel,
                    format_func=format_doi_option,
                    key="doi_multiselect_paras",
                )
                if new_sel:
                    st.session_state["doi_selected_paras"] = new_sel
                    selected_doi_paras = sorted(new_sel)
                else:
                    selected_doi_paras = list(range(1, 33))

                gal_cloze_density = st.session_state.get("gal_cloze_density", "standard")
                num_p = len(selected_doi_paras)
                target_b_lbl = "40 espacios" if gal_cloze_density == "intensive" else "20 espacios" if is_es_ui else ("40 target blanks" if gal_cloze_density == "intensive" else "20 target blanks")
                if num_p <= 2:
                    budget_badge = f"<span class='badge-pill badge-green' style='font-size: 0.82rem;'>📄 {'Hoja de 1 página' if is_es_ui else '1-Page Layout'} ({num_p} {'párrafos' if is_es_ui else 'paragraphs'} • ~{target_b_lbl} + 2 {'preguntas de comprensión' if is_es_ui else 'comprehension questions'})</span>"
                else:
                    budget_badge = f"<span class='badge-pill badge-blue' style='font-size: 0.82rem;'>📑 {'Pliego de 2 páginas' if is_es_ui else '2-Page Front/Back Spread'} ({num_p} {'párrafos' if is_es_ui else 'paragraphs'} • ~{target_b_lbl} + 2 {'preguntas de comprensión' if is_es_ui else 'comprehension questions'})</span>"
                st.markdown(f"<div style='margin-top: 0.40rem;'>{budget_badge}</div>", unsafe_allow_html=True)

        gal_cloze_density = st.session_state.get("gal_cloze_density", "standard")
        if active_tile_code == "read_06_whole_section_cloze":
            is_es_ui = (st.session_state.get("handout_language") == "es")
            with st.container(border=True):
                c_den_lbl, c_den_rad = st.columns([1.2, 2.8])
                with c_den_lbl:
                    st.markdown(
                        f"<div style='font-weight: 700; font-size: 0.90rem; color: #1e3a8a; margin-top: 4px;'>{'Densidad de espacios en blanco:' if is_es_ui else 'CLOZE Blank Density:'}</div>",
                        unsafe_allow_html=True,
                    )
                with c_den_rad:
                    d_opts = ["Standard (20 Blanks)", "Intensive (40 Blanks)"] if not is_es_ui else ["Estándar (20 espacios)", "Intensivo (40 espacios)"]
                    sel_d = st.radio(
                        "CLOZE Blank Density",
                        options=d_opts,
                        index=0 if gal_cloze_density == "standard" else 1,
                        horizontal=True,
                        key="gal_cloze_density_selector",
                        label_visibility="collapsed",
                    )
                    gal_cloze_density = "intensive" if ("Intensive" in sel_d or "Intensivo" in sel_d) else "standard"
                    st.session_state["gal_cloze_density"] = gal_cloze_density

                if gal_cloze_density == "intensive":
                    info_msg = (
                        "⚡ **Modo intensivo activo (40 espacios):** Duplica la participación de lectura activa (~20 espacios por página). La edición con apoyo didáctico incluye un banco de palabras de 20 términos en la Pág. 1 y un banco de 20 términos en la Pág. 2."
                        if is_es_ui else
                        "⚡ **Intensive Mode Active (40 Blanks):** Maximizes active reading engagement (~20 blanks per page). Scaffolded Edition includes a dedicated 20-word bank on Page 1 and a 20-word bank on Page 2."
                    )
                else:
                    info_msg = (
                        "📘 **Modo estándar activo (20 espacios):** Ritmo equilibrado (~10 espacios por página) con 2 preguntas de comprensión al final de la página 2."
                        if is_es_ui else
                        "📘 **Standard Mode Active (20 Blanks):** Balanced pacing (~10 blanks per page) with 2 text-dependent comprehension questions on Page 2."
                    )
                st.caption(info_msg)

        # Build focused handout
        if active_tile_code == "ro_02_multi_section_cause_effect":
            secs_to_use = gal_selected_secs[:3] if len(gal_selected_secs) >= 2 else (gal_ch_sections[:2] if len(gal_ch_sections) >= 2 else gal_selected_secs)

            handout_data = build_multi_section_strategy_handout(
                section_metas=secs_to_use,
                strategy_code=active_tile_code,
                is_scaffolded=is_scaf_ws,
                lang=st.session_state.get("handout_language", "en"),
            )
            gal_sec_code = handout_data["section_code"]
        else:
            try:
                handout_data = build_standalone_strategy_handout(
                    section_meta=gal_selected_sec,
                    strategy_category=active_cat_key,
                    strategy_code=active_tile_code,
                    markdown_text=gal_raw_md,
                    is_scaffolded=is_scaf_ws,
                    lang=st.session_state.get("handout_language", "en"),
                    selected_paragraphs=selected_doi_paras,
                    cloze_density=gal_cloze_density,
                )
            except TypeError:
                importlib.reload(src.packet_builder)
                handout_data = src.packet_builder.build_standalone_strategy_handout(
                    section_meta=gal_selected_sec,
                    strategy_category=active_cat_key,
                    strategy_code=active_tile_code,
                    markdown_text=gal_raw_md,
                    is_scaffolded=is_scaf_ws,
                    lang=st.session_state.get("handout_language", "en"),
                    selected_paragraphs=selected_doi_paras,
                    cloze_density=gal_cloze_density,
                )
            gal_sec_code = str(gal_selected_sec["section_code"])

        std_md = handout_data["student_standard_md"]
        scaf_md = handout_data["student_scaffolded_md"]
        ex_md = handout_data["exemplar_md"]

        active_student_md = scaf_md if is_scaf_ws else std_md
        student_html = format_booklet_for_web(active_student_md)
        teacher_html = format_booklet_for_web(ex_md)

        if is_half_sheet:
            student_html = format_half_sheet_2up(student_html)
            teacher_html = format_half_sheet_2up(teacher_html)

        hs_suffix = "_2Up_HalfSheet" if is_half_sheet else ""
        density_suffix = "_Intensive40" if (active_tile_code == "read_06_whole_section_cloze" and gal_cloze_density == "intensive") else ""
        student_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}{density_suffix}_Student{hs_suffix}.pdf"
        teacher_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}{density_suffix}_Exemplar{hs_suffix}.pdf"
        bundle_filename = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Bundle{hs_suffix}.zip"

        try:
            s_title = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Student{hs_suffix}"
            t_title = f"Chp{gal_ch_num:02d}_Sec{gal_sec_code}_{active_tile_code}_Exemplar{hs_suffix}"
            student_pdf_bytes, teacher_pdf_bytes = compile_both_pdfs_cached(student_html, s_title, teacher_html, t_title)
            single_bundle_zip = create_pdf_bundle_zip({
                student_filename: student_pdf_bytes,
                teacher_filename: teacher_pdf_bytes,
            })
        except Exception as pdf_err:
            logger.warning(f"Could not compile standalone worksheet PDFs: {pdf_err}")
            student_pdf_bytes = b""
            teacher_pdf_bytes = b""
            single_bundle_zip = b""

        # Download & Google Drive Action Bar
        if student_pdf_bytes and teacher_pdf_bytes and single_bundle_zip:
            w_dl1, w_dl2, w_dl3, w_dl4 = st.columns([1.30, 1.45, 1.18, 1.55])
            with w_dl1:
                st.download_button(
                    "Download Student PDF",
                    data=student_pdf_bytes,
                    file_name=student_filename,
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
            with w_dl2:
                st.download_button(
                    "Download Exemplar PDF",
                    data=teacher_pdf_bytes,
                    file_name=teacher_filename,
                    mime="application/pdf",
                    use_container_width=True,
                )
            with w_dl3:
                st.download_button(
                    "Download Both (.zip)",
                    data=single_bundle_zip,
                    file_name=bundle_filename,
                    mime="application/zip",
                    use_container_width=True,
                )
            with w_dl4:
                if st.button("Save to Google Drive (PDFs)", use_container_width=True, key="btn_gdrive_gallery"):
                    with st.spinner("Uploading worksheet & exemplar to Google Drive..."):
                        try:
                            drive_service = get_gdrive_service()
                            if not drive_service:
                                st.error("Google Drive API service could not be initialized.")
                            else:
                                ch_title = chapters_map[gal_ch_num]["chapter_title"]
                                target_f_id, target_f_path, _ = get_target_section_folder(
                                    drive_service,
                                    chapter_num=gal_ch_num,
                                    chapter_title=ch_title,
                                    section_code=gal_sec_code,
                                    section_title=gal_selected_sec["title"],
                                )
                                upload_res = upload_packet_bundle_to_google_drive(
                                    service=drive_service,
                                    student_pdf_bytes=student_pdf_bytes,
                                    student_filename=student_filename,
                                    teacher_pdf_bytes=teacher_pdf_bytes,
                                    teacher_filename=teacher_filename,
                                    parent_folder_id=target_f_id,
                                    folder_path_display=target_f_path,
                                )
                                s_link = upload_res["student"]["link"]
                                t_link = upload_res["teacher"]["link"]
                                st.success(
                                    f"**Saved to Google Drive!**\n\n"
                                    f"- Destination: `{target_f_path}`\n"
                                    f"- Student Handout: [View PDF in Drive]({s_link})\n"
                                    f"- Teacher Answer Key: [View PDF in Drive]({t_link})"
                                )
                        except Exception as ex:
                            logger.error(f"Google Drive upload error: {ex}", exc_info=True)
                            st.error(f"Google Drive synchronization encountered an issue: {ex}")
        else:
            st.info("PDF compilation is initializing. You can review the complete interactive previews below immediately or print directly via your browser (Ctrl+P / Cmd+P).")

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        edition_desc = "Scaffolded" if is_scaf_ws else "Standard"
        layout_desc = "2-Up Half-Sheet" if is_half_sheet else "Full Page"

        # Preview Tabs
        ws_tab1, ws_tab2, ws_tab3 = st.tabs([
            f"Student Handout Preview ({edition_desc} — {layout_desc})",
            f"Teacher Answer Key & Student Exemplar ({layout_desc})",
            "Textbook Source Passage Grounding",
        ])

        with ws_tab1:
            st.markdown(student_html, unsafe_allow_html=True)
            if not is_scaf_ws:
                with st.expander("Compare with Scaffolded Support Edition"):
                    alt_html = format_booklet_for_web(scaf_md)
                    if is_half_sheet:
                        alt_html = format_half_sheet_2up(alt_html)
                    st.markdown(alt_html, unsafe_allow_html=True)
            else:
                with st.expander("Compare with Standard Edition"):
                    alt_html = format_booklet_for_web(std_md)
                    if is_half_sheet:
                        alt_html = format_half_sheet_2up(alt_html)
                    st.markdown(alt_html, unsafe_allow_html=True)

        with ws_tab2:
            st.markdown(teacher_html, unsafe_allow_html=True)

        with ws_tab3:
            if active_tile_code == "ro_02_multi_section_cause_effect":
                combined_md_parts = []
                for s in secs_to_use:
                    p = resolve_file_path(s.get("md_file"))
                    if p.exists():
                        combined_md_parts.append(f"# Section {s['section_code']}: {s['title']} (pp. {s['printed_pages']})\n\n" + p.read_text(encoding="utf-8"))
                multi_raw_md = "\n\n---\n\n".join(combined_md_parts)
                if multi_raw_md:
                    with st.container(height=520):
                        st.markdown(multi_raw_md)
                else:
                    st.warning("Textbook passage markdown files could not be loaded.")
            else:
                if gal_raw_md:
                    with st.container(height=520):
                        st.markdown(gal_raw_md)
                else:
                    st.warning("Textbook passage markdown file could not be loaded.")
