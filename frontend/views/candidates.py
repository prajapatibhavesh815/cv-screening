"""Page: Candidates Review — scalable master-detail (works for 1000+ candidates).

Why it stays fast / compact with large data:
  * Only ONE page of rows (10/25/50) is rendered, never the full list.
  * Compact one-line rows instead of tall cards.
  * Filters/search/sort run on in-memory data fetched once (cached).
  * Page auto-resets to 1 when any filter changes.
  * CSV export of the filtered result.
"""
import csv
import html as pyhtml
import io
import math
from typing import Optional

import streamlit as st

from frontend.data import get_cached_candidates, clear_candidate_caches
from frontend.utils import html
from frontend.components.candidate_card import render_candidate_detail
from frontend.views.settings import get_setting

PAGE_SIZES = [10, 25, 50]
SORT_OPTIONS = [
    "Match Score (Highest First)",
    "Match Score (Lowest First)",
    "Name (A-Z)",
    "Status",
]

_STATUS_CONFIG = {
    "Shortlisted":   {"color": "#15803d", "bg": "#dcfce7", "icon": "✅"},
    "Manual Review": {"color": "#b45309", "bg": "#fef3c7", "icon": "⚠️"},
    "Rejected":      {"color": "#b91c1c", "bg": "#fee2e2", "icon": "❌"},
}


# ── Helpers ───────────────────────────────────────────────────────────────────
def _esc(v) -> str:
    """HTML-escape any value (names/emails come from parsed CVs → untrusted)."""
    return pyhtml.escape(str(v if v is not None else ""))


def _score(c: dict) -> float:
    try:
        return float(c.get("score") or 0)
    except (TypeError, ValueError):
        return 0.0


def _avatar(name: str) -> str:
    parts = (name or "?").strip().split()
    initials = (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper() if parts else "?"
    colors = ["#4f46e5", "#0284c7", "#059669", "#d97706", "#7c3aed", "#db2777"]
    bg = colors[sum(ord(ch) for ch in (name or "A")) % len(colors)]
    return (
        f'<div style="width:36px;height:36px;border-radius:10px;background:{bg};color:#fff;'
        f'font-size:12.5px;font-weight:800;display:flex;align-items:center;justify-content:center;'
        f'flex:none;">{_esc(initials)}</div>'
    )


def _badge(status: str) -> str:
    cfg = _STATUS_CONFIG.get(status, _STATUS_CONFIG["Manual Review"])
    return (
        f'<span style="background:{cfg["bg"]};color:{cfg["color"]};font-size:11px;font-weight:700;'
        f'padding:3px 9px;border-radius:999px;white-space:nowrap;">{cfg["icon"]} {_esc(status)}</span>'
    )


def _score_color(s: int) -> str:
    return "#15803d" if s >= 70 else ("#b45309" if s >= 45 else "#b91c1c")


def _safe_csv_val(val) -> str:
    """Prefix cells starting with formula trigger characters (=, +, -, @) with a single quote."""
    s = str(val if val is not None else "")
    if s and s[0] in ("=", "+", "-", "@"):
        return f"'{s}"
    return s


def _to_csv(rows: list) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Name", "Email", "Status", "Score", "Matched Skills"])
    for c in rows:
        w.writerow([
            _safe_csv_val(c.get("name", "")),
            _safe_csv_val(c.get("email", "")),
            _safe_csv_val(c.get("status", "")),
            int(_score(c)),
            _safe_csv_val(", ".join(c.get("matched_skills") or [])),
        ])
    return buf.getvalue()


def _apply_filters(cands: list, status: str, query: str, sort_order: str) -> list:
    out = cands
    if status != "All":
        out = [c for c in out if c.get("status") == status]

    q = query.strip().lower()
    if q:
        def hit(c):
            if q in (c.get("name") or "").lower() or q in (c.get("email") or "").lower():
                return True
            skills = (c.get("matched_skills") or []) + (c.get("skills") or [])
            return any(q in str(s).lower() for s in skills)
        out = [c for c in out if hit(c)]

    if sort_order == "Match Score (Highest First)":
        out = sorted(out, key=_score, reverse=True)
    elif sort_order == "Match Score (Lowest First)":
        out = sorted(out, key=_score)
    elif sort_order == "Name (A-Z)":
        out = sorted(out, key=lambda x: (x.get("name") or "").lower())
    elif sort_order == "Status":
        out = sorted(out, key=lambda x: x.get("status") or "")
    return out


# ── Sections ──────────────────────────────────────────────────────────────────
def _header(role_name: str):
    html(f"""
        <div style="margin-bottom:18px;">
            <div style="font-size:22px;font-weight:800;color:#0f172a;letter-spacing:-0.02em;">
                Candidates Review &amp; Talent Pool
            </div>
            <div style="font-size:13px;color:#64748b;margin-top:2px;">
                Review AI-screened profiles, inspect matching rationale and update hiring decisions for <b>{_esc(role_name)}</b>.
            </div>
        </div>
    """)


def _metrics(total, shortlisted, manual, rejected, avg_score):
    cols = st.columns(5)
    data = [
        ("Total Candidates", total, "#4f46e5", "👥", "In pipeline"),
        ("Shortlisted", shortlisted, "#15803d", "✅", "Ready for interview"),
        ("Manual Review", manual, "#b45309", "⚠️", "Requires evaluation"),
        ("Rejected", rejected, "#b91c1c", "❌", "Did not meet criteria"),
        ("Average Match", f"{avg_score}%", "#0284c7", "🎯", "Overall role fit"),
    ]
    for col, (title, val, color, icon, sub) in zip(cols, data):
        with col:
            html(f"""
                <div class="cr-stat-box">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-size:11.5px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:0.05em;">{title}</span>
                        <span style="font-size:16px;">{icon}</span>
                    </div>
                    <div style="font-size:26px;font-weight:800;color:{color};margin:6px 0 2px;">{val}</div>
                    <div style="font-size:11px;color:#94a3b8;">{sub}</div>
                </div>
            """)


def _filter_bar(counts: dict):
    status_options = [f"{k} ({v})" for k, v in counts.items()]
    current = st.session_state.get("cand_filter_pro_status", "All")
    idx = next((i for i, o in enumerate(status_options) if o.startswith(current + " (")), 0)

    with st.container(key="card_filters_pro"):
        c_status, c_search, c_sort, c_size, c_refresh = st.columns(
            [2.6, 3, 2.4, 1.1, 0.7], vertical_alignment="bottom"
        )
        with c_status:
            label = st.selectbox("Filter by Status", status_options, index=idx, key="select_cand_filter_status")
            status = label.split(" (")[0]
            st.session_state["cand_filter_pro_status"] = status
        with c_search:
            query = st.text_input(
                "Search Candidates",
                placeholder="Search name, email or skill...",
                key="input_cand_search_pro",
            )
        with c_sort:
            sort_order = st.selectbox("Sort Candidates", SORT_OPTIONS, index=0, key="select_cand_sort_pro")
        with c_size:
            pref_size = get_setting("default_page_size") or 10
            init_idx = PAGE_SIZES.index(pref_size) if pref_size in PAGE_SIZES else 0
            page_size = st.selectbox("Per page", PAGE_SIZES, index=init_idx, key="select_cand_page_size")
        with c_refresh:
            if st.button("↺", key="btn_refresh_candidates_pro", help="Refresh candidate list", width="stretch"):
                clear_candidate_caches()
                st.rerun()
    return status, query, sort_order, page_size


def _pager(total_items: int, page_size: int, key_suffix: str):
    """Prev / Next controls. Returns nothing; mutates session_state['cand_page']."""
    pages = max(1, math.ceil(total_items / page_size))
    page = min(max(1, st.session_state.get("cand_page", 1)), pages)
    st.session_state["cand_page"] = page

    c_prev, c_info, c_next = st.columns([1, 2, 1], vertical_alignment="center")
    with c_prev:
        if st.button("← Prev", key=f"cand_prev_{key_suffix}", disabled=page <= 1, width="stretch"):
            st.session_state["cand_page"] = page - 1
            st.rerun()
    with c_info:
        start = (page - 1) * page_size + 1
        end = min(page * page_size, total_items)
        html(f'<div style="text-align:center;font-size:12.5px;color:#64748b;">'
             f'{start}–{end} of {total_items} &nbsp;·&nbsp; Page {page}/{pages}</div>')
    with c_next:
        if st.button("Next →", key=f"cand_next_{key_suffix}", disabled=page >= pages, width="stretch"):
            st.session_state["cand_page"] = page + 1
            st.rerun()
    return page


def _roster_row(cand: dict, selected_id):
    cid = cand["id"]
    status = cand.get("status", "Manual Review")
    sc = int(_score(cand))
    is_sel = cid == selected_id

    if is_sel:
        # Highlight the selected row (Streamlit exposes container keys as .st-key-<key>)
        html(f"""<style>
            .st-key-row_{cid} {{ border:2px solid #6366f1 !important; background:#fcfdff !important;
                                 box-shadow:0 4px 12px rgba(99,102,241,0.12); }}
        </style>""")

    with st.container(key=f"row_{cid}", border=True):
        c_av, c_info, c_stat, c_btn = st.columns([0.6, 3, 1.9, 1.1], vertical_alignment="center")
        with c_av:
            html(_avatar(cand.get("name", "?")))
        with c_info:
            html(f"""
                <div style="font-size:13.5px;font-weight:800;color:#0f172a;line-height:1.2;
                            white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(cand.get('name', 'Unknown'))}</div>
                <div style="font-size:11.5px;color:#64748b;white-space:nowrap;overflow:hidden;
                            text-overflow:ellipsis;">{_esc(cand.get('email') or 'No email')}</div>
            """)
        with c_stat:
            html(f"""
                <div style="display:flex;align-items:center;gap:8px;justify-content:flex-end;">
                    {_badge(status)}
                    <span style="font-size:15px;font-weight:800;color:{_score_color(sc)};min-width:38px;text-align:right;">{sc}%</span>
                </div>
            """)
        with c_btn:
            if st.button(
                "Viewing" if is_sel else "View",
                key=f"btn_select_cand_{cid}",
                type="primary" if is_sel else "secondary",
                width="stretch",
            ):
                st.session_state["selected_inspector_cand_id"] = cid
                st.rerun()


# ── Main ──────────────────────────────────────────────────────────────────────
def render_candidates(selected_job_id: Optional[int], selected_job: Optional[dict]):
    role_name = selected_job.get("title", "All Roles") if selected_job else "All Roles"
    _header(role_name)

    all_cands = get_cached_candidates(job_id=selected_job_id) or []

    total = len(all_cands)
    shortlisted = sum(1 for c in all_cands if c.get("status") == "Shortlisted")
    manual = sum(1 for c in all_cands if c.get("status") == "Manual Review")
    rejected = sum(1 for c in all_cands if c.get("status") == "Rejected")
    avg_score = round(sum(_score(c) for c in all_cands) / total) if total else 0

    _metrics(total, shortlisted, manual, rejected, avg_score)
    st.write("")

    counts = {"All": total, "Shortlisted": shortlisted, "Manual Review": manual, "Rejected": rejected}
    status, query, sort_order, page_size = _filter_bar(counts)

    # Reset to page 1 whenever any filter changes
    sig = (selected_job_id, status, query.strip().lower(), sort_order, page_size)
    if st.session_state.get("cand_filter_sig") != sig:
        st.session_state["cand_filter_sig"] = sig
        st.session_state["cand_page"] = 1

    filtered = _apply_filters(all_cands, status, query, sort_order)
    st.write("")

    if not filtered:
        with st.container(key="card_cand_empty"):
            html("""
                <div style="text-align:center;padding:48px 20px;">
                    <div style="font-size:42px;margin-bottom:12px;">🔍</div>
                    <div style="font-size:16px;font-weight:800;color:#0f172a;margin-bottom:4px;">No candidates match your criteria</div>
                    <div style="font-size:13px;color:#64748b;max-width:420px;margin:0 auto;">
                        Try clearing the search or changing the status filter.
                    </div>
                </div>
            """)
        return

    # Keep a valid selection
    ids = [c["id"] for c in filtered]
    if st.session_state.get("selected_inspector_cand_id") not in ids:
        st.session_state["selected_inspector_cand_id"] = ids[0]
    selected_id = st.session_state["selected_inspector_cand_id"]

    col_list, col_inspector = st.columns([1.2, 1.4], gap="large")

    # ── Left: paginated roster ────────────────────────────────────────────────
    with col_list:
        with st.container(key="card_cand_roster"):
            c_t, c_dl = st.columns([2, 1.3], vertical_alignment="center")
            with c_t:
                html(f"""
                    <div style="display:flex;align-items:center;gap:8px;">
                        <div style="font-size:15px;font-weight:800;color:#0f172a;">Candidate Roster</div>
                        <span style="background:#eef2ff;color:#4f46e5;font-size:11.5px;font-weight:700;padding:3px 9px;border-radius:999px;">
                            {len(filtered)} Profile{'s' if len(filtered) != 1 else ''}
                        </span>
                    </div>
                """)
            with c_dl:
                st.download_button(
                    "⬇ Export CSV",
                    data=_to_csv(filtered),
                    file_name="candidates.csv",
                    mime="text/csv",
                    key="btn_export_cands",
                    width="stretch",
                )

            page = _pager(len(filtered), page_size, "top")
            start = (page - 1) * page_size
            for cand in filtered[start:start + page_size]:
                _roster_row(cand, selected_id)

            if page_size >= 25:  # long page → repeat pager at the bottom
                _pager(len(filtered), page_size, "bottom")

    # ── Right: inspector ──────────────────────────────────────────────────────
    with col_inspector:
        selected = next((c for c in all_cands if c["id"] == selected_id), None)
        if selected:
            render_candidate_detail(selected)
        else:
            html("""
                <div style="background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:32px;text-align:center;">
                    <div style="font-size:32px;margin-bottom:8px;">📄</div>
                    <div style="font-size:15px;font-weight:700;color:#0f172a;">Select a candidate from the roster</div>
                </div>
            """)


render = render_candidates