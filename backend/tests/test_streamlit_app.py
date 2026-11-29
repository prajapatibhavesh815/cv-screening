"""Streamlit AppTest Verification Suite.

Tests that all 5 pages render without any unhandled exceptions:
1. When backend is online.
2. When backend is offline / unreachable (graceful degradation).
"""
import os
import sys
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
APP_PATH = str(ROOT_DIR / "frontend" / "app.py")

PAGES = [
    "Dashboard",
    "Batch CV Screening",
    "Candidates Review",
    "Email Automation",
    "Settings",
]


def test_streamlit_pages_render_without_exception():
    """
    Test 1: AppTest initializes frontend/app.py and navigates across all 5 pages.
    Asserts zero unhandled exceptions on each page view.
    """
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception, f"Dashboard exception: {[str(e) for e in at.exception]}"

    for page_name in PAGES:
        at.session_state["nav_page"] = page_name
        at.run()
        assert not at.exception, f"Page '{page_name}' threw exception: {[str(e) for e in at.exception]}"


def test_streamlit_graceful_handling_when_backend_offline(monkeypatch):
    """
    Test 2: When backend connection is dead/unreachable, all 5 pages
    must render gracefully without throwing uncaught exceptions.
    """
    from frontend.api_client import client
    monkeypatch.setattr(client, "base_url", "http://127.0.0.1:59999")

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception, f"Offline Dashboard crashed: {[str(e) for e in at.exception]}"

    for page_name in PAGES:
        at.session_state["nav_page"] = page_name
        at.run()
        assert not at.exception, f"Offline Page '{page_name}' crashed: {[str(e) for e in at.exception]}"
