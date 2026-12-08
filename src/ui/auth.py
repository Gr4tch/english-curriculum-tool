"""Passcode authentication gate and clean session logout."""

from __future__ import annotations

import hmac
import os
import re

import streamlit as st


def _render_clean_html_local(html_str: str) -> None:
    clean = re.sub(r">\s*\n\s*<", "><", html_str.strip())
    clean = re.sub(r"\n\s*", " ", clean)
    st.markdown(clean, unsafe_allow_html=True)


def get_expected_passcode() -> str:
    """Reads APP_PASSCODE exclusively from Streamlit secrets or environment variables."""
    expected = ""
    try:
        if "APP_PASSCODE" in st.secrets:
            expected = str(st.secrets["APP_PASSCODE"]).strip()
    except Exception:
        pass
    if not expected and "APP_PASSCODE" in os.environ:
        expected = os.environ["APP_PASSCODE"].strip()
    return expected


def perform_logout() -> None:
    """Clears authentication state and any query params, then reruns."""
    st.session_state["authenticated"] = False
    try:
        if "auth" in st.query_params:
            del st.query_params["auth"]
    except Exception:
        pass
    st.rerun()


def verify_access() -> bool:
    """Passcode protection gate without URL query-param bypasses or hardcoded defaults."""
    if st.session_state.get("authenticated", False):
        return True

    expected = get_expected_passcode()

    _render_clean_html_local(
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
        """
    )

    if not expected:
        st.error(
            "Studio passcode is not configured. Set `APP_PASSCODE` in Streamlit Secrets "
            "or environment variables to enable access."
        )
        return False

    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.form("teacher_login_form"):
            entered_code = st.text_input("Teacher Passcode", type="password", placeholder="Enter passcode...")
            login_btn = st.form_submit_button("Access Studio", use_container_width=True, type="primary")
            if login_btn:
                if entered_code and hmac.compare_digest(entered_code.strip(), expected):
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Incorrect passcode. Please check your credentials.")
    return False
