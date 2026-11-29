"""Left navigation. Two modes: expanded (full) and collapsed (icon rail)."""
import streamlit as st

from frontend.api_client import client
from frontend.config import NAV_NAMES, SYSTEM_PAGES
from frontend.data import ensure_default_job
from frontend.state import current_page, go_to, is_collapsed, toggle_sidebar
from frontend.utils import html

LOGO_ICON = (
    '<div style="width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,#4f46e5,#6366f1);'
    'display:flex;align-items:center;justify-content:center;flex:none;">'
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg></div>'
)


def _toggle_button(collapsed: bool):
    st.button(
        " ",
        key="sidebar_toggle",
        icon=":material/keyboard_double_arrow_right:" if collapsed else ":material/keyboard_double_arrow_left:",
        help="Expand sidebar" if collapsed else "Collapse sidebar",
        on_click=toggle_sidebar,
        width="stretch",
    )


def _header(collapsed: bool):
    if collapsed:
        html(f'<div style="display:flex;justify-content:center;padding-bottom:12px;">{LOGO_ICON}</div>')
        _toggle_button(True)
    else:
        c1, c2 = st.columns([5, 1.3], vertical_alignment="center")
        with c1:
            html(f"""
                <div style="display:flex;align-items:center;gap:12px;padding:2px 4px;">
                    {LOGO_ICON}
                    <div>
                        <div style="font-size:17px;font-weight:800;color:#fff;letter-spacing:-0.02em;line-height:1.1;">TalentAI</div>
                        <div style="font-size:9px;font-weight:700;color:#5a6e8f;letter-spacing:0.14em;margin-top:3px;">ENTERPRISE ATS</div>
                    </div>
                </div>
            """)
        with c2:
            _toggle_button(False)
    html('<div class="side-divider"></div>')


def _nav_button(i: int, name: str, collapsed: bool):
    st.button(
        name,
        key=f"nav_{i}",
        type="primary" if current_page() == name else "secondary",
        width="stretch",
        on_click=go_to,
        args=(name,),
        help=name if collapsed else None,
    )


def _nav(collapsed: bool):
    sys_pages = globals().get("SYSTEM_PAGES", ["Settings"])
    for i, name in enumerate(NAV_NAMES):
        if name not in sys_pages:
            _nav_button(i, name, collapsed)

    if any(name in sys_pages for name in NAV_NAMES):
        if collapsed:
            html('<div class="side-divider"></div>')
        else:
            html('<div class="side-divider"></div><div class="side-label" style="margin-top:20px;margin-bottom:12px;padding-bottom:4px;">System</div>')
        for i, name in enumerate(NAV_NAMES):
            if name in sys_pages:
                _nav_button(i, name, collapsed)


def _status(collapsed: bool):
    online = client.check_health()
    dot = "#10b981" if online else "#ef4444"
    color = "#34d399" if online else "#f87171"
    text = "Backend Online" if online else "Backend Offline"
    if collapsed:
        html(f"""
            <div title="{text} · Port 8002" style="margin-top:40px;display:flex;justify-content:center;">
                <span style="height:10px;width:10px;border-radius:50%;background:{dot};box-shadow:0 0 8px {dot};display:inline-block;"></span>
            </div>
        """)
        return
    html(f"""
        <div style="background:#0c1426;border:1px solid #18253d;border-radius:10px;padding:12px 14px;margin-top:40px;">
            <div style="display:flex;align-items:center;gap:8px;">
                <span style="height:7px;width:7px;background:{dot};border-radius:50%;box-shadow:0 0 6px {dot};display:inline-block;"></span>
                <span style="font-size:12px;font-weight:700;color:{color};">{text}</span>
            </div>
            <div style="font-size:10.5px;color:#50617e;margin:2px 0 0 15px;">Port 8002</div>
            <div style="height:1px;background:#142036;margin:10px 0 8px 0;"></div>
            <div style="font-size:9.5px;font-weight:700;color:#475a7c;letter-spacing:0.1em;margin-bottom:4px;">SYSTEM STACK</div>
            <div style="display:flex;flex-direction:column;gap:3px;font-size:11px;color:#7b8ea9;">
                <div>FastAPI + RapidOCR</div>
                <div>Multi-factor AI Matching</div>
            </div>
        </div>
    """)


def render_sidebar():
    """Draws the sidebar navigation. Target role selection is located in the top header."""
    collapsed = is_collapsed()
    with st.sidebar:
        _header(collapsed)
        if not collapsed:
            html('<div class="side-label" style="margin-top:18px;margin-bottom:12px;padding-bottom:4px;">Workspace</div>')
        _nav(collapsed)
        html('<div class="side-divider"></div>')
        # _status(collapsed)

    jobs = ensure_default_job()
    options = {j["id"]: j["title"] for j in jobs}
    stored = st.session_state.get("selected_job_id")
    if stored not in options and options:
        stored = list(options.keys())[0]
        st.session_state["selected_job_id"] = stored

    job = next((j for j in jobs if j["id"] == stored), None) if stored else None
    return stored, job