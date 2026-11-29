"""Session state + navigation helpers."""
import streamlit as st

from frontend.config import DEFAULT_PAGE


def init_state():
    st.session_state.setdefault("active_nav", DEFAULT_PAGE)
    st.session_state.setdefault("sidebar_collapsed", False)


def current_page() -> str:
    return st.session_state["active_nav"]


def go_to(page: str):
    """Use as on_click callback: on_click=go_to, args=("Batch CV Screening",)"""
    st.session_state["active_nav"] = page


def is_collapsed() -> bool:
    return st.session_state.get("sidebar_collapsed", False)


def toggle_sidebar():
    st.session_state["sidebar_collapsed"] = not is_collapsed()