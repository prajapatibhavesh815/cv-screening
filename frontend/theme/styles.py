"""All CSS lives here. Styled blocks are st.container(key=...) -> class ".st-key-<key>"."""
import streamlit as st

from frontend.config import NAV_ITEMS
from frontend.utils import icon_uri

BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}
[data-testid="stAppViewContainer"], .main { background: #f1f5f9 !important; }
[data-testid="stMainBlockContainer"] { padding: 0 2rem 2rem 2rem !important; max-width: 1400px !important; }
header[data-testid="stHeader"] { background: transparent !important; height: 0 !important; }
.stDeployButton, [data-testid="stToolbar"], footer { display: none !important; }

/* Modern floating status pill when page/action is executing */
[data-testid="stStatusWidget"] {
    display: inline-flex !important;
    position: fixed !important;
    top: 14px !important;
    right: 24px !important;
    z-index: 999999 !important;
    background: #ffffff !important;
    border: 1px solid #c7d2fe !important;
    border-radius: 999px !important;
    padding: 6px 16px !important;
    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.18) !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    color: #4338ca !important;
}
[data-testid="stStatusWidget"] svg {
    stroke: #4f46e5 !important;
    fill: #4f46e5 !important;
}

/* Modern branded page loading spinner */
div[data-testid="stSpinner"] {
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: #ffffff !important;
    border: 1px solid #e0e7ff !important;
    border-radius: 12px !important;
    padding: 16px 22px !important;
    margin: 14px 0 !important;
    box-shadow: 0 4px 14px rgba(99, 102, 241, 0.08) !important;
    color: #4338ca !important;
    font-weight: 700 !important;
    font-size: 13.5px !important;
}
div[data-testid="stSpinner"] > div {
    border-top-color: #6366f1 !important;
    border-left-color: #6366f1 !important;
}
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display: flex !important; z-index: 999999 !important; }

/* ---------------- SIDEBAR ---------------- */
[data-testid="stSidebar"] { background: #080e1b !important; border-right: 1px solid #141e33 !important; }
[data-testid="stSidebar"][aria-expanded="true"] { width: 272px !important; min-width: 272px !important; }
[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding: 0 !important; }
[data-testid="stSidebarUserContent"] { padding: 22px 16px 16px 16px !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span { color: #7b8ea9; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.35rem !important; }

.side-label {
    font-size: 10.5px;
    font-weight: 700;
    color: #475a7c;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    margin: 22px 0 14px 4px !important;
    padding-bottom: 6px !important;
    display: block !important;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-label) {
    margin-top: 10px !important;
    margin-bottom: 8px !important;
}
.st-key-nav_0 {
    margin-top: 6px !important;
}
.side-divider { height: 1px; background: #1f2d49; margin: 16px -16px 10px -16px; }

[class*="st-key-nav_"] button {
    justify-content: flex-start !important; text-align: left !important;
    background: transparent !important; border: 1px solid transparent !important;
    border-radius: 8px !important; padding: 9px 14px !important; min-height: 0 !important;
    box-shadow: none !important; position: relative;
}
[class*="st-key-nav_"] button [data-testid="stMarkdownContainer"] { width: 100%; }
[class*="st-key-nav_"] button p {
    color: #7b8ea9 !important; font-size: 13.5px !important; font-weight: 500 !important;
    margin: 0 !important; display: flex !important; align-items: center !important; gap: 12px !important;
}
[class*="st-key-nav_"] button p::before {
    content: ""; display: inline-block; width: 18px; height: 18px; flex: none;
    background-repeat: no-repeat; background-position: center; background-size: contain;
}
[class*="st-key-nav_"] button:hover { background: #111a2f !important; transform: none !important; }
[class*="st-key-nav_"] button:hover p { color: #ffffff !important; }
[class*="st-key-nav_"] button[kind="primary"] { background: #1c274c !important; border: 1px solid rgba(99, 102, 241, 0.25) !important; }
[class*="st-key-nav_"] button[kind="primary"] p { color: #ffffff !important; font-weight: 600 !important; }
[class*="st-key-nav_"] button[kind="primary"]::before {
    content: ""; position: absolute; left: 0; top: 8px; bottom: 8px; width: 3px; background: #6366f1; border-radius: 0 3px 3px 0;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div { background: #0e1628 !important; border: 1px solid #1a2742 !important; border-radius: 10px !important; min-height: 44px; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #f1f5f9 !important; font-size: 13.5px !important; font-weight: 500 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #7b8ea9 !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] { background: #0b1122 !important; border: 1px solid #1a2742 !important; border-radius: 10px !important; margin-top: 8px; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: 10px 14px !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover { background: #0e1628 !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary p { color: #9fb0cb !important; font-size: 13px !important; font-weight: 500 !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] input,
[data-testid="stSidebar"] [data-testid="stExpander"] textarea { background: #070d1a !important; border: 1px solid #1a2742 !important; color: #f1f5f9 !important; border-radius: 6px !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] button[kind="secondary"] { background: #1c274c !important; color: #fff !important; border: 1px solid #2a3a6b !important; }

/* our own sidebar toggle replaces Streamlit's native collapse */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid="stSidebarResizeHandle"] { display: none !important; }
.st-key-sidebar_toggle button {
    background: transparent !important; border: 1px solid #1a2742 !important; border-radius: 8px !important;
    min-height: 34px !important; height: 34px; padding: 0 !important; box-shadow: none !important;
}
.st-key-sidebar_toggle button, .st-key-sidebar_toggle button * { color: #7b8ea9 !important; }
.st-key-sidebar_toggle button:hover { background: #111a2f !important; }
.st-key-sidebar_toggle button:hover * { color: #ffffff !important; }

/* --- sidebar fixes: pull logo to the top, left-align nav, dark selectbox --- */
[data-testid="stSidebarHeader"] { display: none !important; height: 0 !important; padding: 0 !important; margin: 0 !important; }
[data-testid="stSidebarUserContent"] { padding-top: 14px !important; }

[class*="st-key-nav_"] button,
[class*="st-key-nav_"] button > div,
[class*="st-key-nav_"] button [data-testid="stMarkdownContainer"] {
    justify-content: flex-start !important; text-align: left !important; width: 100%;
}
[class*="st-key-nav_"] button p { justify-content: flex-start !important; text-align: left !important; }

[data-testid="stSidebar"] [data-testid="stSelectbox"] div { background-color: #0e1628 !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
    border: 1px solid #1a2742 !important; border-radius: 10px !important; min-height: 44px;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] * { color: #f1f5f9 !important; font-size: 13.5px !important; font-weight: 500 !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg { fill: #7b8ea9 !important; }

/* ---------------- TOP BAR (title | target role switcher | status) ---------------- */
.st-key-topbar { background: #ffffff; border-bottom: 1px solid #e2e8f0; margin: 0 -2rem 22px -2rem; padding: 12px 2rem 14px 2rem; }
.st-key-topbar .crumb { font-size: 11px; font-weight: 600; color: #64748b; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 4px; }
.st-key-topbar h1 { font-size: 24px; font-weight: 800; color: #0f172a; margin: 0; padding: 0; letter-spacing: -0.02em; line-height: 1.1; }
.pill-ok { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; border-radius: 999px; padding: 0 14px; height: 38px; font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; gap: 7px; }
.pill-ok i { width: 7px; height: 7px; border-radius: 50%; background: #10b981; display: inline-block; }

.st-key-topbar [data-baseweb="select"] > div {
    background: #f8fafc !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 9px !important;
    min-height: 40px !important;
    height: 40px !important;
    cursor: pointer !important;
    transition: all 0.15s ease !important;
}
.st-key-topbar [data-baseweb="select"]:hover > div {
    border-color: #6366f1 !important;
    background: #ffffff !important;
    box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.15) !important;
}
.st-key-topbar [data-baseweb="select"] * {
    color: #0f172a !important;
    font-size: 13px !important;
    font-weight: 600 !important;
}
.st-key-topbar [data-baseweb="select"] svg {
    fill: #6366f1 !important;
}
.st-key-topbar [data-testid="stSelectbox"] { margin: 0 !important; }
.st-key-btn_hdr_new_job button {
    background: #eef2ff !important;
    color: #4338ca !important;
    border: 1px solid #c7d2fe !important;
    border-radius: 9px !important;
    height: 40px !important;
    min-height: 40px !important;
    font-size: 12.5px !important;
    font-weight: 700 !important;
    padding: 0 10px !important;
}
.st-key-btn_hdr_new_job button:hover {
    background: #e0e7ff !important;
    border-color: #818cf8 !important;
    color: #3730a3 !important;
}

/* ---------------- DROPDOWN POPOVER & MENU (BaseWeb Global Fix) ---------------- */
div[data-baseweb="popover"] {
    z-index: 9999999 !important;
}
div[data-baseweb="popover"] > div {
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.15), 0 8px 10px -6px rgba(0, 0, 0, 0.1) !important;
    overflow: hidden !important;
}
div[data-baseweb="popover"] ul[role="listbox"] {
    background: #ffffff !important;
    padding: 6px !important;
}
div[data-baseweb="popover"] li[role="option"] {
    background: transparent !important;
    color: #0f172a !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 9px 14px !important;
    border-radius: 6px !important;
    cursor: pointer !important;
    transition: background 0.15s ease, color 0.15s ease !important;
}
div[data-baseweb="popover"] li[role="option"]:hover,
div[data-baseweb="popover"] li[role="option"][aria-selected="true"] {
    background: #eef2ff !important;
    color: #4f46e5 !important;
    font-weight: 600 !important;
}

/* ---------------- MODAL / DIALOG BACKDROP BLUR & STYLING ---------------- */
div[data-testid="stDialog"],
.stDialog,
div.react-aria-ModalOverlay,
div[data-baseweb="modal"],
div[data-baseweb="backdrop"] {
    position: fixed !important;
    inset: 0 !important;
    background-color: rgba(15, 23, 42, 0.55) !important;
    backdrop-filter: blur(10px) !important;
    -webkit-backdrop-filter: blur(10px) !important;
    z-index: 9999999 !important;
}

div[data-testid="stDialog"] > div,
div[role="dialog"],
div.react-aria-ModalOverlay [role="dialog"] {
    background-color: #ffffff !important;
    border-radius: 16px !important;
    border: 1px solid rgba(226, 232, 240, 0.8) !important;
    box-shadow: 0 25px 50px -12px rgba(15, 23, 42, 0.35), 0 0 0 1px rgba(0, 0, 0, 0.05) !important;
}

div[data-testid="stDialog"] h2,
div[data-testid="stDialog"] [data-testid="stDialogTitle"] {
    color: #0f172a !important;
    font-size: 20px !important;
    font-weight: 800 !important;
    letter-spacing: -0.02em !important;
}

div[data-testid="stDialog"] button[kind="primary"],
div[data-testid="stDialog"] button[data-testid="stBaseButton-primary"],
div.react-aria-ModalOverlay button[kind="primary"] {
    background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    height: 44px !important;
    box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35) !important;
    transition: all 0.15s ease !important;
}

div[data-testid="stDialog"] button[kind="primary"]:hover,
div[data-testid="stDialog"] button[data-testid="stBaseButton-primary"]:hover,
div.react-aria-ModalOverlay button[kind="primary"]:hover {
    background: linear-gradient(135deg, #4338ca 0%, #4f46e5 100%) !important;
    box-shadow: 0 6px 18px rgba(99, 102, 241, 0.45) !important;
    transform: translateY(-1px) !important;
}

div[data-testid="stDialog"] button[aria-label="Close"]:hover {
    background: #f1f5f9 !important;
    border-radius: 8px !important;
}

div[data-testid="stDialog"] input:focus,
div[data-testid="stDialog"] textarea:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2) !important;
}


/* ---------------- HERO ---------------- */
.st-key-hero { background: linear-gradient(115deg, #0f172a 0%, #131c3a 60%, #1a2550 100%); border: 1px solid #1e293b; border-radius: 14px; padding: 26px 30px; }
.hero-eyebrow { color: #93a4c8; font-size: 10.5px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; }
.hero-title { color: #fff; font-size: 26px; font-weight: 800; letter-spacing: -0.02em; margin: 8px 0 6px; }
.hero-sub { color: #b6c2da; font-size: 13.5px; line-height: 1.55; margin: 0; max-width: 440px; }
.hero-chip { display: inline-flex; align-items: center; gap: 8px; margin-top: 14px; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); border-radius: 6px; padding: 5px 12px; font-size: 11.5px; font-weight: 600; color: #dbe4f5; }
.hero-note { color: #93a4c8; font-size: 11.5px; text-align: center; margin-top: 10px; }
.st-key-hero_upload button { background: #6c6ff2 !important; color: #fff !important; border: none !important; border-radius: 8px !important; height: 44px; font-weight: 600 !important; box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35) !important; }
.st-key-hero_upload button p { color: #fff !important; }
.st-key-hero_upload button:hover { background: #5b5ee6 !important; }

/* ---------------- SECTIONS / METRICS ---------------- */
.section-head { display: flex; justify-content: space-between; align-items: flex-end; margin: 26px 0 12px; }
.section-title { color: #0f172a; font-size: 16px; font-weight: 800; letter-spacing: -0.01em; }
.section-cap { color: #64748b; font-size: 12px; margin-top: 2px; }
.tag-quiet { font-size: 10.5px; font-weight: 700; color: #94a3b8; letter-spacing: 0.08em; text-transform: uppercase; }
.metric-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px 18px; min-height: 124px; }
.metric-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
.metric-label { color: #475569; font-size: 12px; font-weight: 600; }
.metric-icon { width: 28px; height: 28px; border-radius: 8px; display: flex; align-items: center; justify-content: center; }
.metric-value { color: #0f172a; font-size: 28px; font-weight: 800; letter-spacing: -0.02em; line-height: 1; }
.metric-note { color: #94a3b8; font-size: 11.5px; margin-top: 10px; }

/* ---------------- PANELS / CARDS ---------------- */
[class*="st-key-panel_"], [class*="st-key-card_"] { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 22px 24px; }
.st-key-card_preset { background: #f0f9ff; border: 1px dashed #38bdf8; }
.panel-title { color: #0f172a; font-size: 15px; font-weight: 800; }
.panel-sub { color: #64748b; font-size: 12px; margin: 3px 0 14px; }
.panel-head { display: flex; justify-content: space-between; align-items: flex-start; }
.count-pill { background: #f1f5f9; color: #64748b; padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 700; }

.donut-wrap { position: relative; width: 132px; height: 132px; margin: 22px auto 14px; }
.donut-wrap svg { width: 132px; height: 132px; transform: rotate(-90deg); }
.donut-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.donut-center b { font-size: 26px; font-weight: 800; color: #0f172a; line-height: 1; }
.donut-center span { font-size: 10px; font-weight: 600; color: #94a3b8; margin-top: 3px; }
.empty-title { text-align: center; font-weight: 700; font-size: 14px; color: #1e293b; }
.empty-sub { text-align: center; font-size: 12px; color: #64748b; margin-top: 3px; }
.legend { display: flex; justify-content: center; gap: 18px; font-size: 11.5px; font-weight: 600; color: #64748b; border-top: 1px solid #f1f5f9; padding-top: 14px; margin-top: 22px; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.legend i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.empty-icon { width: 44px; height: 44px; border-radius: 50%; background: #eef2ff; color: #6366f1; display: flex; align-items: center; justify-content: center; margin: 22px auto 12px; }

.tbl { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.tbl th { text-align: left; font-size: 10.5px; font-weight: 700; color: #94a3b8; letter-spacing: 0.06em; text-transform: uppercase; padding: 10px 8px; border-bottom: 1px solid #f1f5f9; border-top: 1px solid #f1f5f9; background: #fafbfd; }
.tbl td { padding: 11px 8px; border-bottom: 1px solid #f1f5f9; color: #1e293b; }
.badge { padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.b-ok { background: #dbeafe; color: #1d4ed8; }
.b-no { background: #ffe4e6; color: #be123c; }
.b-mid { background: #fef3c7; color: #b45309; }

.st-key-btn_panel_screening { display: flex; justify-content: center; }
.st-key-btn_panel_screening button { background: #eef2ff !important; color: #4338ca !important; border: 1px solid #e0e7ff !important; border-radius: 8px !important; font-weight: 600 !important; }
.st-key-btn_panel_screening button p { color: #4338ca !important; }
.app-footer { display: flex; justify-content: space-between; font-size: 11.5px; color: #94a3b8; padding: 22px 0 6px; margin-top: 8px; }

/* ════════════════════════════════════════
   CANDIDATES REVIEW PAGE
   ════════════════════════════════════════ */

.cr-page-title { font-size: 20px; font-weight: 800; color: #0f172a; letter-spacing: -0.02em; }
.cr-page-sub   { font-size: 12px; color: #94a3b8; margin-top: 2px; }

/* Filter card */
.st-key-card_filters { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 22px 14px; }

/* Stats strip */
.cr-stat {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 16px; text-align: center;
}
.cr-stat-icon  { font-size: 20px; margin-bottom: 6px; }
.cr-stat-val   { font-size: 28px; font-weight: 800; line-height: 1; }
.cr-stat-label { font-size: 11px; font-weight: 600; color: #94a3b8; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.06em; }

/* Candidate list card */
.st-key-card_cand_list { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 22px; }

/* Individual candidate row card */
.cr-card {
    display: flex; justify-content: space-between; align-items: center;
    border: 1px solid #f1f5f9; border-radius: 10px; padding: 14px 16px;
    margin: 8px 0; background: #fafbfd; transition: border-color 0.15s, box-shadow 0.15s;
}
.cr-card:hover { border-color: #c7d2fe; box-shadow: 0 2px 8px rgba(99,102,241,0.08); background: #fff; }
.cr-card-left  { display: flex; align-items: center; gap: 14px; flex: 1; min-width: 0; }
.cr-card-info  { flex: 1; min-width: 0; }
.cr-card-name  { font-size: 14px; font-weight: 700; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cr-card-meta  { font-size: 12px; color: #64748b; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cr-card-skills { margin-top: 6px; }
.cr-skill-tag  {
    display: inline-block; background: #eef2ff; color: #4f46e5;
    font-size: 11px; font-weight: 600; padding: 2px 8px;
    border-radius: 4px; margin: 2px 3px 2px 0;
}
.cr-card-right { display: flex; align-items: center; gap: 14px; flex: none; }
.cr-status-pill {
    font-size: 11.5px; font-weight: 700; padding: 4px 12px;
    border-radius: 999px; white-space: nowrap;
}
.cr-score-bar-track {
    width: 80px; height: 4px; background: #f1f5f9;
    border-radius: 999px; margin-top: 6px; overflow: hidden;
}
.cr-score-bar-fill { height: 4px; border-radius: 999px; }

/* Profile inspector card */
.st-key-card_inspect { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 22px 24px; }
.st-key-card_empty_cands { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; }

/* ════════════════════════════════════════
   CANDIDATE DETAIL CARD
   ════════════════════════════════════════ */

.cd-header {
    display: flex; align-items: center; gap: 16px;
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px 12px 0 0;
    padding: 20px 22px; margin-bottom: 0;
}
.cd-avatar {
    width: 52px; height: 52px; border-radius: 50%; flex: none;
    color: #fff; font-size: 16px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
}
.cd-header-info { flex: 1; min-width: 0; }
.cd-name  { font-size: 19px; font-weight: 800; color: #0f172a; }
.cd-meta  { font-size: 12.5px; color: #64748b; margin-top: 4px; }
.cd-header-score { text-align: right; flex: none; }
.cd-score-num { font-size: 32px; font-weight: 800; line-height: 1; margin-top: 6px; }
.cd-score-pct { font-size: 16px; }
.cd-score-label { font-size: 10.5px; color: #94a3b8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; }
.cd-score-track { height: 5px; background: #f1f5f9; border-radius: 0 0 12px 12px; overflow: hidden; margin-bottom: 16px; }
.cd-score-fill  { height: 5px; }

.cd-rationale {
    background: #f8fafc; border-left: 4px solid #6366f1;
    border-radius: 0 10px 10px 0; padding: 14px 18px; margin-bottom: 10px;
}
.cd-rationale-label {
    display: flex; align-items: center; gap: 7px;
    font-weight: 700; color: #4f46e5; font-size: 11.5px;
    text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 7px;
}
.cd-rationale-body { font-size: 13.5px; color: #334155; line-height: 1.65; }

/* 3-column section cards */
[class*="cd_skills_"], [class*="cd_edu_"], [class*="cd_exp_"], [class*="cd_action_"] {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px 18px;
}
.cd-section-title { font-size: 13.5px; font-weight: 800; color: #0f172a; margin-bottom: 10px; }
.cd-group-label { font-size: 10.5px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 5px; }
.cd-list-item  { display: flex; gap: 8px; font-size: 13px; color: #334155; margin: 6px 0; align-items: flex-start; }
.cd-list-dot   { width: 6px; height: 6px; border-radius: 50%; background: #6366f1; flex: none; margin-top: 6px; }
.cd-empty-col  { font-size: 12.5px; color: #94a3b8; margin-top: 4px; }

/* ════════════════════════════════════════
   EMAIL AUTOMATION PAGE
   ════════════════════════════════════════ */

/* Hero dispatch card */
.st-key-card_email_hero {
    background: linear-gradient(115deg,#0f172a 0%,#131c3a 60%,#1a2550 100%);
    border: 1px solid #1e293b; border-radius: 14px; padding: 28px 30px;
}
.em-hero-eyebrow { color: #93a4c8; font-size: 10.5px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; }
.em-hero-title   { color: #fff; font-size: 24px; font-weight: 800; margin: 8px 0 6px; letter-spacing: -0.02em; }
.em-hero-sub     { color: #b6c2da; font-size: 13.5px; line-height: 1.6; max-width: 460px; }
.em-mock-badge   {
    display: inline-block; margin-top: 14px;
    background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14);
    color: #93c5fd; font-size: 12px; font-weight: 600;
    padding: 5px 12px; border-radius: 6px;
}
/* Button in dark card */
.st-key-card_email_hero button[kind="primary"] {
    background: linear-gradient(135deg,#4f46e5,#6366f1) !important;
    border: none !important; border-radius: 10px !important;
    height: 44px !important; font-weight: 700 !important;
    box-shadow: 0 4px 14px rgba(99,102,241,0.4) !important;
}

/* Log cards */
.st-key-card_email_logs { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 22px; }
.st-key-card_email_empty { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; }

.em-log-row {
    display: flex; align-items: center; gap: 16px;
    border: 1px solid #f1f5f9; border-radius: 10px;
    padding: 14px 16px; margin: 8px 0; background: #fafbfd;
    transition: border-color 0.15s;
}
.em-log-row:hover { border-color: #c7d2fe; background: #fff; }
.em-log-type {
    display: flex; flex-direction: column; align-items: center;
    gap: 3px; flex: none; width: 60px;
}
.em-log-type-icon  { font-size: 20px; }
.em-log-type-label { font-size: 10px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; }
.em-log-main { flex: 1; min-width: 0; }
.em-log-subj { font-size: 13.5px; font-weight: 700; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.em-log-meta { font-size: 12px; color: #64748b; margin-top: 3px; }
.em-log-right { display: flex; flex-direction: column; align-items: flex-end; gap: 5px; flex: none; }
.em-log-time { font-size: 11px; color: #94a3b8; }

/* Preview card */
.st-key-card_email_preview { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 22px; }
.em-meta-chip {
    background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
    padding: 8px 12px; margin-bottom: 10px;
}
.em-meta-chip span { display: block; font-size: 10px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; }
.em-meta-chip b { font-size: 13px; color: #0f172a; }

/* ── Info banner (used across pages) ── */
.info-banner {
    display: flex; align-items: flex-start; gap: 10px;
    background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 9px;
    padding: 11px 14px; font-size: 13px; color: #0369a1; margin-bottom: 12px;
}

/* ── Result banner (batch screening) ── */
.result-banner {
    display: flex; gap: 0; border: 1px solid #e2e8f0; border-radius: 12px;
    overflow: hidden; margin: 20px 0 4px;
}
.result-stat {
    flex: 1; display: flex; flex-direction: column; align-items: center;
    padding: 16px 10px; background: #fff; border-right: 1px solid #f1f5f9;
}
.result-stat:last-child { border-right: none; }
.rs-num { font-size: 26px; font-weight: 800; line-height: 1; }
.rs-label { font-size: 11px; font-weight: 600; color: #94a3b8; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.06em; }
.rs-green { color: #15803d; }
.rs-amber { color: #b45309; }
.rs-red   { color: #b91c1c; }
.rs-grey  { color: #334155; }

/* ── Screening action card ── */
.st-key-card_screen_action { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 22px; }

/* ════════════════════════════════════════
   BATCH CV SCREENING PAGE
   ════════════════════════════════════════ */

/* Page sub-heading */
.bs-page-sub { font-size: 13.5px; color: #64748b; margin: -14px 0 18px; }

/* Step indicator */
.bs-steps {
    display: flex; align-items: center; gap: 0;
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 18px 24px; margin-bottom: 4px;
}
.bs-step { display: flex; align-items: center; gap: 12px; flex: 1; }
.bs-step-line { flex: 0.6; height: 1px; background: #e2e8f0; margin: 0 8px; }
.bs-step-circle {
    width: 32px; height: 32px; border-radius: 50%; flex: none;
    background: linear-gradient(135deg,#4f46e5,#6366f1); color: #fff;
    font-size: 13px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 2px 8px rgba(99,102,241,0.35);
}
.bs-step-circle-idle {
    background: #f1f5f9 !important; color: #94a3b8 !important;
    box-shadow: none !important;
}
.bs-step-title { font-size: 13px; font-weight: 700; color: #0f172a; }
.bs-step-sub   { font-size: 11.5px; color: #94a3b8; margin-top: 1px; }

/* Screening-for bar */
.st-key-card_screening_for {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 16px 22px;
}
.st-key-card_jd_detail {
    background: #fafbfd; border: 1px solid #e2e8f0; border-radius: 0 0 12px 12px;
    border-top: none; padding: 16px 22px;
}
.sf-label { font-size: 10px; font-weight: 700; letter-spacing: 0.12em; color: #94a3b8; text-transform: uppercase; margin-bottom: 4px; }
.sf-role  { display: flex; align-items: center; gap: 8px; font-size: 18px; font-weight: 800; color: #0f172a; }
.sf-hint  { font-size: 11.5px; color: #94a3b8; margin-top: 4px; }

/* Upload card */
.st-key-card_upload {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 22px;
}
.bs-upload-title { font-size: 15px; font-weight: 800; color: #0f172a; margin-bottom: 4px; }
.bs-upload-sub   { font-size: 13px; color: #64748b; margin-bottom: 14px; }
.bs-filetypes    { font-size: 11.5px; color: #94a3b8; margin-top: 10px; }
.bs-privacy      { font-size: 11px; color: #b0bec5; margin-top: 4px; }

/* File uploader zone */
.st-key-card_upload [data-testid="stFileUploader"] section {
    border: 2px dashed #c7d2fe !important;
    background: #f8f9ff !important;
    border-radius: 10px !important;
    padding: 28px 20px !important;
}
.st-key-card_upload [data-testid="stFileUploader"] section:hover {
    border-color: #6366f1 !important;
    background: #eef2ff !important;
}

/* Sample preset card */
.st-key-card_preset {
    background: #fafbff; border: 1px solid #e0e7ff; border-radius: 12px; padding: 20px 20px;
    height: 100%;
}
.bs-preset-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.bs-optional {
    font-size: 10px; font-weight: 700; letter-spacing: 0.12em; color: #6366f1;
    background: #eef2ff; padding: 3px 8px; border-radius: 6px;
}
.bs-preset-title { font-size: 15px; font-weight: 800; color: #0f172a; margin-bottom: 4px; }
.bs-preset-sub   { font-size: 12.5px; color: #64748b; margin-bottom: 14px; }
.bs-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
.bs-chip {
    background: #fff; border: 1px solid #e0e7ff; color: #4f46e5;
    font-size: 11.5px; font-weight: 600; padding: 4px 10px; border-radius: 6px;
}

/* Notify row */
.st-key-card_notify {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px 22px;
}
.notify-sub { font-size: 12px; color: #94a3b8; margin-top: 2px; }

/* Action bar */
.st-key-card_action_bar {
    background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 16px 22px;
}
.ab-title { font-size: 14px; font-weight: 700; color: #0f172a; }
.ab-sub   { font-size: 12px; color: #94a3b8; margin-top: 2px; }
.ab-ready { font-size: 14px; font-weight: 700; color: #15803d; }
.ab-count {
    font-size: 13px; font-weight: 700; color: #4f46e5;
    background: #eef2ff; border: 1px solid #c7d2fe;
    padding: 6px 14px; border-radius: 999px; text-align: center;
}

/* Start button */
.st-key-card_action_bar button[kind="primary"] {
    height: 44px !important; border-radius: 10px !important;
    font-size: 14px !important; font-weight: 700 !important;
    background: linear-gradient(135deg,#4f46e5,#6366f1) !important;
    box-shadow: 0 4px 14px rgba(99,102,241,0.35) !important;
}

/* ── Candidate stats mini row ── */
.mini-stat { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 16px; text-align: center; }
.mini-stat-val { font-size: 26px; font-weight: 800; line-height: 1; }
.mini-stat-label { font-size: 11px; font-weight: 600; color: #94a3b8; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.06em; }

/* ── Pro Candidate & Email Card Containers ── */
.cr-stat-box {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
    min-height: 100px;
}
.st-key-card_filters_pro {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}
.st-key-card_cand_roster {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}
.st-key-card_email_dispatch_pro {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px 24px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}
.st-key-card_email_filter_bar {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}
.st-key-card_email_history_roster {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}
.st-key-card_email_viewer_pro {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02);
}

/* ── Empty panel ── */
.empty-panel { text-align: center; padding: 40px 20px; }
.empty-icon-lg { font-size: 36px; margin-bottom: 10px; }

/* ── Candidate header card ── */
.cand-header {
    display: flex; justify-content: space-between; align-items: flex-start;
    background: #fff; border: 1px solid #e2e8f0; border-radius: 10px;
    padding: 18px 20px; margin-bottom: 0;
}
.cand-name { font-size: 20px; font-weight: 800; color: #0f172a; }
.cand-meta { font-size: 13px; color: #64748b; margin-top: 4px; }
.cand-score { font-size: 26px; font-weight: 800; margin-top: 6px; }
.score-bar-track {
    height: 5px; background: #f1f5f9; border-radius: 0 0 10px 10px;
    margin-bottom: 16px; overflow: hidden;
}
.score-bar-fill { height: 5px; border-radius: 0 0 6px 6px; transition: width 0.4s ease; }

/* ── AI rationale box ── */
.rationale-box {
    background: #f8fafc; border-left: 4px solid #6366f1;
    border-radius: 0 8px 8px 0; padding: 14px 16px; margin-bottom: 4px;
}
.rationale-label { font-weight: 700; color: #4f46e5; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; }
.rationale-body { font-size: 13.5px; color: #334155; line-height: 1.6; }

/* ── Skills sections ── */
.section-mini-title { font-size: 14px; font-weight: 800; color: #0f172a; margin: 10px 0 8px; }
.skills-group-label { font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; margin: 8px 0 4px; }
.exp-item { font-size: 13px; color: #334155; margin: 4px 0; }

/* ── Settings ── */
.cache-item { display: flex; flex-direction: column; }
.cache-key { font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; }
.cache-val { font-size: 14px; font-weight: 700; color: #0f172a; margin-top: 2px; }
.about-chip {
    background: #f1f5f9; color: #475569; border: 1px solid #e2e8f0;
    border-radius: 999px; padding: 5px 14px; font-size: 12px; font-weight: 600;
}

/* ---------------- MAIN CONTROLS ---------------- */
[data-testid="stMainBlockContainer"] button[kind="primary"] { background: #4f46e5; color: #fff; border: none; border-radius: 8px; font-weight: 600; }
[data-testid="stMainBlockContainer"] button[kind="primary"]:hover { background: #4338ca; }
[data-testid="stMainBlockContainer"] button[kind="secondary"] { background: #fff; color: #334155; border: 1px solid #cbd5e1; border-radius: 8px; font-weight: 600; }
[data-testid="stDataFrame"] { border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden; }
[data-testid="stFileUploader"] section { border: 1px dashed #93c5fd; background: #f8fbff; border-radius: 12px; }
.stProgress > div > div > div > div { background: #4f46e5 !important; }
"""


def _nav_icon_css() -> str:
    css = []
    for i, (_, inner) in enumerate(NAV_ITEMS):
        normal = icon_uri(inner, "#7b8ea9")
        active = icon_uri(inner, "#a5b4fc")
        css.append(
            f'.st-key-nav_{i} button p::before {{ background-image: url("{normal}"); }}'
            f'.st-key-nav_{i} button:hover p::before, .st-key-nav_{i} button[kind="primary"] p::before '
            f'{{ background-image: url("{active}"); }}'
        )
    return "\n".join(css)


EXPANDED_CSS = """
[data-testid="stSidebar"], [data-testid="stSidebar"][aria-expanded="true"] {
    width: 272px !important; min-width: 272px !important; max-width: 272px !important;
}
"""

COLLAPSED_CSS = """
[data-testid="stSidebar"], [data-testid="stSidebar"][aria-expanded="true"] {
    width: 76px !important; min-width: 76px !important; max-width: 76px !important;
}
[data-testid="stSidebarUserContent"] { padding: 18px 10px 16px 10px !important; }
[class*="st-key-nav_"] button { justify-content: center !important; padding: 11px 0 !important; }
[class*="st-key-nav_"] button [data-testid="stMarkdownContainer"] { width: auto; }
[class*="st-key-nav_"] button, [class*="st-key-nav_"] button > div, [class*="st-key-nav_"] button [data-testid="stMarkdownContainer"] { justify-content: center !important; }
[class*="st-key-nav_"] button p { font-size: 0 !important; gap: 0 !important; justify-content: center !important; }
[class*="st-key-nav_"] button[kind="primary"]::before { top: 10px; bottom: 10px; }
.side-divider { margin: 14px -10px 10px -10px; }
"""


def inject_css(collapsed: bool = False):
    mode = COLLAPSED_CSS if collapsed else EXPANDED_CSS
    st.markdown(f"<style>{BASE_CSS}\n{_nav_icon_css()}\n{mode}</style>", unsafe_allow_html=True)