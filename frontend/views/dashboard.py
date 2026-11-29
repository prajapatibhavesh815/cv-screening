"""Dashboard — Executive / Recruitment overview.

Aggregate stats + a paginated "Recently screened candidates" table.
The full searchable list lives on the Candidates page.
"""
import html as _html
import math
from typing import Optional

import streamlit as st

try:
    from frontend.data import get_cached_analytics
    from frontend.state import go_to
    from frontend.utils import html, svg
    from frontend.components.cards import metric_card, donut_svg, status_badge
except ImportError:
    from data import get_cached_analytics
    from state import go_to
    from utils import html, svg
    from components.cards import metric_card, donut_svg, status_badge

SCREENING_PAGE = "Batch CV Screening"
CANDIDATES_PAGE = "Candidates Review"      # Matches the exact route in PAGES dict
RECENT_PAGE_SIZE = 8


# ── Helpers ───────────────────────────────────────────────────────────────────
def _esc(v) -> str:
    return _html.escape(str(v if v is not None else ""))


def _int(v, default: int = 0) -> int:
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return default


def _pct(part: int, whole: int) -> int:
    return round(part * 100 / whole) if whole else 0


def _score_text(v) -> str:
    try:
        return f"{round(float(v))}%"
    except (TypeError, ValueError):
        return "—"


# ── Sections ──────────────────────────────────────────────────────────────────
def _hero(role_title: str):
    with st.container(key="hero"):
        html(f"""
            <div class="hero-eyebrow">Talent Intelligence Platform</div>
            <div class="hero-title">Recruitment Overview</div>
            <p class="hero-sub">Track candidate screening, shortlist decisions and recruitment activity in one place.</p>
            <span class="hero-chip">{svg('briefcase', '#dbe4f5', 13)}{role_title}</span>
        """)


def _metrics(uploaded, processed, shortlisted, rejected, manual):
    html("""
        <div class="section-head">
            <div>
                <div class="section-title">Screening performance</div>
                <div class="section-cap">Candidate pipeline summary for the selected job role</div>
            </div>
            <div class="tag-quiet">All time</div>
        </div>
    """)
    items = [
        ("Total CVs uploaded", uploaded, "file", "#eef2ff", "#4f46e5", "All received resumes"),
        ("CVs processed", processed, "zap", "#dcfce7", "#15803d", "Successfully analysed"),
        ("Shortlisted", shortlisted, "check", "#dbeafe", "#1d4ed8", "Strong profile matches"),
        ("Rejected", rejected, "x", "#ffe4e6", "#be123c", "Below role requirements"),
        ("Manual review", manual, "clock", "#fef3c7", "#b45309", "Needs recruiter attention"),
    ]
    for col, item in zip(st.columns(5), items):
        with col:
            html(metric_card(*item))


def _decision_panel(shortlisted, manual, rejected, screened):
    with st.container(key="panel_decision"):
        html("""
            <div class="panel-title">Candidate decision breakdown</div>
            <div class="panel-sub">How screened profiles are categorised</div>
        """)
        html(f"""
            <div class="donut-wrap">
                <svg viewBox="0 0 36 36">{donut_svg(shortlisted, manual, rejected)}</svg>
                <div class="donut-center"><b>{screened}</b><span>screened</span></div>
            </div>
        """)
        if screened == 0:
            html("""
                <div class="empty-title">No screening results yet</div>
                <div class="empty-sub">Results will appear after your first CV batch.</div>
            """)
        html(f"""
            <div class="legend">
                <span><i style="background:#2563eb"></i>Shortlisted ({shortlisted} · {_pct(shortlisted, screened)}%)</span>
                <span><i style="background:#ef4444"></i>Rejected ({rejected} · {_pct(rejected, screened)}%)</span>
                <span><i style="background:#f59e0b"></i>Manual review ({manual} · {_pct(manual, screened)}%)</span>
            </div>
        """)


def _pager(total_items: int, page_size: int) -> int:
    """Prev / Next controls for the recent table. Returns the current page (1-based)."""
    pages = max(1, math.ceil(total_items / page_size))
    page = min(max(1, st.session_state.get("dash_recent_page", 1)), pages)
    st.session_state["dash_recent_page"] = page

    c_prev, c_info, c_next = st.columns([1, 2, 1], vertical_alignment="center")
    with c_prev:
        if st.button("← Prev", key="dash_recent_prev", disabled=page <= 1, width="stretch"):
            st.session_state["dash_recent_page"] = page - 1
            st.rerun()
    with c_info:
        start = (page - 1) * page_size + 1
        end = min(page * page_size, total_items)
        html(f'<div style="text-align:center;font-size:12.5px;color:#64748b;">'
             f'{start}–{end} of {total_items} &nbsp;·&nbsp; Page {page}/{pages}</div>')
    with c_next:
        if st.button("Next →", key="dash_recent_next", disabled=page >= pages, width="stretch"):
            st.session_state["dash_recent_page"] = page + 1
            st.rerun()
    return page


def _recent_panel(recent: list, job_id: Optional[int]):
    # Back to page 1 when the selected job changes
    if st.session_state.get("dash_recent_job") != job_id:
        st.session_state["dash_recent_job"] = job_id
        st.session_state["dash_recent_page"] = 1

    total = len(recent)
    with st.container(key="panel_recent"):
        html(f"""
            <div class="panel-head">
                <div>
                    <div class="panel-title">Recently screened candidates</div>
                    <div class="panel-sub">Latest candidate profiles processed by the AI engine</div>
                </div>
                <span class="count-pill">{total} total</span>
            </div>
        """)

        if not recent:
            html(f"""
                <table class="tbl"><thead><tr><th>Candidate</th><th>Match score</th><th>Decision</th><th>Screened</th></tr></thead></table>
                <div class="empty-icon">{svg('users', '#6366f1', 22)}</div>
                <div class="empty-title">Your next great hire starts here</div>
                <div class="empty-sub" style="margin-bottom:16px;">No candidates processed yet. Upload your first batch to get started.</div>
            """)
            st.button(
                "Open Batch CV Screening  →",
                key="btn_panel_screening",
                type="secondary",
                on_click=go_to,
                args=(SCREENING_PAGE,),
            )
            return

        page = _pager(total, RECENT_PAGE_SIZE) if total > RECENT_PAGE_SIZE else 1
        start = (page - 1) * RECENT_PAGE_SIZE
        rows = ""
        for c in recent[start:start + RECENT_PAGE_SIZE]:
            when = str(c.get("created_at") or c.get("screened_at") or "—")[:10]
            rows += (
                "<tr>"
                f"<td><b>{_esc(c.get('name') or 'Unknown')}</b><br>"
                f"<span style='color:#94a3b8;font-size:11px'>{_esc(c.get('filename') or '—')}</span></td>"
                f"<td>{_esc(_score_text(c.get('score')))}</td>"
                f"<td>{status_badge(c.get('status'))}</td>"
                f"<td>{_esc(when)}</td>"
                "</tr>"
            )
        html(
            "<table class='tbl'><thead><tr><th>Candidate</th><th>Match score</th>"
            "<th>Decision</th><th>Screened</th></tr></thead><tbody>" + rows + "</tbody></table>"
        )
        st.button(
            "View all candidates  →",
            key="btn_panel_all_candidates",
            type="secondary",
            on_click=go_to,
            args=(CANDIDATES_PAGE,),
        )


# ── Main ──────────────────────────────────────────────────────────────────────
def render_dashboard(selected_job_id: Optional[int], selected_job: Optional[dict]):
    """Render Executive / Recruitment Dashboard overview."""
    role_title = _esc(selected_job.get("title")) if selected_job else "All Jobs"

    stats = (get_cached_analytics(selected_job_id) if selected_job_id else {}) or {}
    if not isinstance(stats, dict):
        stats = {}

    uploaded = _int(stats.get("total_uploaded", stats.get("total_candidates", 0)))
    processed = _int(stats.get("total_processed", stats.get("processed_count", 0)))
    shortlisted = _int(stats.get("total_shortlisted"))
    rejected = _int(stats.get("total_rejected"))
    manual = _int(stats.get("total_manual_review"))
    screened = shortlisted + manual + rejected

    _hero(role_title)
    _metrics(uploaded, processed, shortlisted, rejected, manual)

    st.write("")
    left, right = st.columns([1, 1.65], gap="large")
    with left:
        _decision_panel(shortlisted, manual, rejected, screened)
    with right:
        _recent_panel(stats.get("recent_candidates") or [], selected_job_id)

    html("""
        <div class="app-footer">
            <div>TalentAI Enterprise ATS</div>
            <div>AI-assisted screening. Recruiter-led decisions.</div>
        </div>
    """)


render = render_dashboard