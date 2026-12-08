"""Cached CSS loader injecting consolidated design-tokens.css."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSS_PATH = PROJECT_ROOT / "design-tokens.css"


@st.cache_data(show_spinner=False)
def _load_css_text(mtime: float = 0.0) -> str:
    if not CSS_PATH.exists():
        return ""
    return CSS_PATH.read_text(encoding="utf-8")


def inject_studio_styles() -> None:
    """Injects design-tokens.css into the Streamlit page once per rerun."""
    mtime = CSS_PATH.stat().st_mtime if CSS_PATH.exists() else 0.0
    css_text = _load_css_text(mtime)
    if css_text:
        st.markdown(f"<style>\n{css_text}\n</style>", unsafe_allow_html=True)
