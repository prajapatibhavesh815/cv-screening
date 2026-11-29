"""Email Automation & Audit Trail Management Component.

Provides:
- One-click notification trigger for shortlisted candidates & HR.
- Live transmission statistics (Total, Delivered, Duplicates blocked, Candidate vs HR).
- Search, filter, and pagination across email delivery logs.
- Detailed message inspection: Subject, Recipient, Candidate, Timestamp, and live rendered HTML template.
"""
import csv
import html as pyhtml
import io
import math
from typing import Optional
from collections import defaultdict
import streamlit as st

try:
    from frontend.api_client import client
    from frontend.utils import html
except ImportError:
    from api_client import client
    from utils import html


def get_setting(key: str, default=None):
    """Safely retrieve UI settings without triggering circular import on frontend.views."""
    try:
        from frontend.views.settings import get_setting as _gs
        return _gs(key, default)
    except Exception:
        return default


FETCH_LIMIT = 200          # Fetches up to 200 logs from backend
PAGE_SIZES = [5,10, 25, 50]

_STATUS_CONFIG = {
    "SENT":       {"label": "Delivered",             "color": "#15803d", "bg": "#dcfce7", "icon": "✅"},
    "MOCK_SENT":  {"label": "Mock Delivered",        "color": "#0369a1", "bg": "#e0f2fe", "icon": "🔵"},
    "DUPLICATE":  {"label": "Duplicate Safeguarded", "color": "#b45309", "bg": "#fef3c7", "icon": "🛡️"},
    "FAILED":     {"label": "Delivery Failed",       "color": "#b91c1c", "bg": "#fee2e2", "icon": "❌"},
}


def _esc(v) -> str:
    return pyhtml.escape(str(v if v is not None else ""))


def _is_hr(log: dict) -> bool:
    return "HR" in (log.get("email_type") or "").upper()


def _type_badge(log: dict) -> tuple:
    if _is_hr(log):
        return "🏢 HR Team Alert", "#eff6ff", "#1d4ed8"
    return "👤 Candidate Invitation", "#fdf4ff", "#a21caf"


def _status_pill(status: str) -> str:
    cfg = _STATUS_CONFIG.get(status, {"label": status or "Unknown", "color": "#475569", "bg": "#f1f5f9", "icon": "ℹ️"})
    return (
        f'<span style="background:{cfg["bg"]};color:{cfg["color"]};padding:3px 9px;'
        f'border-radius:999px;font-size:11px;font-weight:700;display:inline-flex;align-items:center;gap:4px;'
        f'white-space:nowrap;">{cfg["icon"]} {_esc(cfg["label"])}</span>'
    )


def _fmt_time(v) -> str:
    return str(v or "—")[:19].replace("T", " ")


def _to_csv(rows: list) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Log ID", "Sent At", "Email Type", "Status", "Recipient", "Candidate", "Subject", "Body Preview"])
    for l in rows:
        w.writerow([
            l.get("id"),
            _fmt_time(l.get("sent_at")),
            l.get("email_type", ""),
            l.get("status", ""),
            l.get("recipient_email", ""),
            l.get("candidate_name", ""),
            l.get("subject", ""),
            l.get("body_preview", ""),
        ])
    return buf.getvalue()


@st.cache_data(ttl=15, show_spinner=False)
def _load_logs(limit: int) -> list:
    """Fetch logs from backend without crashing if limit > 200."""
    logs = client.get_email_logs(limit=min(limit, 200)) or []
    return sorted(logs, key=lambda l: str(l.get("sent_at") or ""), reverse=True)


@st.cache_data(ttl=120, show_spinner=False)
def _load_preview_html(log_id: int) -> str:
    return client.get_email_preview_html(log_id)


def _render_header():
    html("""
        <div style="margin-bottom:18px;">
            <div style="font-size:22px;font-weight:800;color:#0f172a;letter-spacing:-0.02em;">
                Email Automation &amp; Transmission History
            </div>
            <div style="font-size:13px;color:#64748b;margin-top:2px;">
                Review pending candidate notifications, grant recruiter authorization, monitor email delivery, and inspect message templates.
            </div>
        </div>
    """)


def _render_pending_approvals_card(selected_job_id: Optional[int]):
    """Staged recruiter approval queue for shortlisted candidates before email dispatch."""
    pending_candidates = client.get_pending_emails(job_id=selected_job_id)

    with st.container(key="card_email_pending_approvals"):
        if not pending_candidates:
            html("""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:14px 18px;margin-bottom:16px;display:flex;align-items:center;gap:12px;">
                    <span style="font-size:18px;">✅</span>
                    <div>
                        <div style="font-size:13px;font-weight:700;color:#0f172a;">All Shortlisted Notifications Cleared</div>
                        <div style="font-size:12px;color:#64748b;">No candidates currently waiting in the recruiter authorization queue.</div>
                    </div>
                </div>
            """)
            return

        n_pending = len(pending_candidates)
        html(f"""
            <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:12px;padding:16px 20px;margin-bottom:16px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div style="display:flex;align-items:center;gap:10px;">
                        <span style="font-size:22px;">⏳</span>
                        <div>
                            <div style="font-size:16px;font-weight:800;color:#92400e;">Pending Recruiter Approvals ({n_pending})</div>
                            <div style="font-size:12px;color:#b45309;margin-top:2px;">
                                Human recruiter approval required before sending interview invitations or HR digest summaries.
                            </div>
                        </div>
                    </div>
                    <span style="background:#fef3c7;color:#92400e;font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;border:1px solid #fde68a;">
                        Recruiter Gatekeeper Active
                    </span>
                </div>
            </div>
        """)

        # Quick approve all button
        c_all1, c_all2 = st.columns([3, 1], vertical_alignment="center")
        with c_all1:
            st.caption("Review individual candidate authorization below or approve all staged notifications at once.")
        with c_all2:
            if st.button("⚡ Approve All Pending", key="btn_approve_all_pending", type="primary", width="stretch"):
                with st.spinner("Authorizing and dispatching all pending emails..."):
                    res = client.trigger_notifications(
                        job_id=selected_job_id,
                        notify_hr=True,
                        notify_candidate=True,
                        force_resend=False,
                    )
                if res:
                    st.session_state["email_flash_msg"] = ("ok", res.get("message", "All pending notifications approved & dispatched."))
                    _load_logs.clear()
                    st.rerun()

        # Render each pending candidate
        for cand in pending_candidates:
            cid = cand.get("id")
            name = cand.get("name") or "Unknown"
            email = cand.get("email") or "Not provided"
            score = round(cand.get("score") or 0)
            role = cand.get("job_title") or "Candidate"

            with st.expander(f"👤 {name} · Match {score}% · {email} (Awaiting Sign-off)", expanded=True):
                col_info, col_controls = st.columns([2, 1.2])
                with col_info:
                    st.markdown(f"**Role:** {role} &nbsp;|&nbsp; **Score:** {score}%")
                    st.markdown(f"**Rationale:** {cand.get('reasoning') or 'Met job shortlisting requirements.'}")
                with col_controls:
                    c_app_c = st.checkbox("Approve Candidate Invite", value=True, key=f"p_cand_{cid}")
                    c_app_h = st.checkbox("Approve HR Alert", value=True, key=f"p_hr_{cid}")
                    if st.button("🚀 Authorize Dispatch", key=f"btn_p_app_{cid}", width="stretch"):
                        with st.spinner(f"Dispatching notification for {name}..."):
                            res = client.approve_email(
                                candidate_id=cid,
                                approve_hr=c_app_h,
                                approve_candidate=c_app_c,
                            )
                        if res:
                            st.session_state["email_flash_msg"] = ("ok", res.get("message", f"Notification dispatched for {name}."))
                            _load_logs.clear()
                            st.rerun()


def _render_dispatch_card(selected_job_id: Optional[int]):
    with st.container(key="card_email_dispatch_pro"):
        c_desc, c_action = st.columns([1.6, 1.2], vertical_alignment="center", gap="large")
        with c_desc:
            html("""
                <div style="display:flex;gap:14px;align-items:flex-start;">
                    <div style="width:44px;height:44px;border-radius:12px;background:#eef2ff;color:#4f46e5;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none;box-shadow:0 2px 6px rgba(79,70,229,0.15);">
                        ✉️
                    </div>
                    <div>
                        <div style="font-size:16px;font-weight:800;color:#0f172a;">Dispatch Recruitment Emails</div>
                        <div style="font-size:12.5px;color:#64748b;margin-top:3px;line-height:1.45;">
                            Sends interview advancement emails to all shortlisted candidates and dispatches candidate summary alerts to the recruitment team.
                        </div>
                        <div style="margin-top:8px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                            <span style="background:#f0fdf4;color:#15803d;border:1px solid #bbf7d0;font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;">
                                🛡️ Deduplication Guard Active
                            </span>
                            <span style="background:#eff6ff;color:#1d4ed8;border:1px solid #bfdbfe;font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;">
                                🧪 Safe Sandbox Mock Mode
                            </span>
                        </div>
                    </div>
                </div>
            """)
        with c_action:
            force_resend = st.checkbox(
                "Bypass duplicate safeguard (Force Resend)",
                value=False,
                key="chk_force_resend_emails",
                help="Send notifications even if candidate was already emailed previously.",
            )
            if force_resend:
                st.caption("⚠️ Candidates may receive repeated emails if already notified.")

            if st.button("🚀  Dispatch Shortlist Notifications", key="btn_trigger_notifs_pro", type="primary", width="stretch"):
                with st.spinner("Preparing and dispatching notification templates..."):
                    res = client.trigger_notifications(
                        job_id=selected_job_id,
                        notify_hr=True,
                        notify_candidate=True,
                        force_resend=force_resend,
                    )
                if res:
                    st.session_state["email_flash_msg"] = ("ok", res.get("message", "Email notifications triggered successfully!"))
                    _load_logs.clear()
                else:
                    st.session_state["email_flash_msg"] = ("err", "Failed to dispatch emails. Ensure backend server is reachable on port 8002.")
                st.rerun()


def _render_kpi_strip(logs: list):
    total = len(logs)
    sent = sum(1 for l in logs if l.get("status") in ("SENT", "MOCK_SENT"))
    dup = sum(1 for l in logs if l.get("status") == "DUPLICATE")
    failed = sum(1 for l in logs if l.get("status") == "FAILED")
    hr_alerts = sum(1 for l in logs if _is_hr(l))
    cand_invites = total - hr_alerts

    boxes = [
        ("Total Dispatched", total, "#4f46e5", "📨", f"{cand_invites} candidates · {hr_alerts} HR"),
        ("Successfully Sent", sent, "#15803d", "✅", "Sandbox / Live SMTP"),
        ("Duplicates Prevented", dup, "#b45309", "🛡️", "Spam protection active"),
        ("Failed Deliveries", failed, "#b91c1c", "⚠️", "Needs attention" if failed else "Zero errors"),
    ]

    for col, (title, val, color, icon, sub) in zip(st.columns(4), boxes):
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


def _render_filters():
    with st.container(key="card_email_filter_bar"):
        f_search, f_type, f_status, f_size, f_reload = st.columns([3, 2, 2, 1.1, 0.7], vertical_alignment="bottom")
        with f_search:
            search_kw = st.text_input(
                "Search History",
                placeholder="Search candidate name or email...",
                key="input_email_hist_search",
            )
        with f_type:
            type_filter = st.selectbox(
                "Recipient Type",
                ["All Recipients", "👤 Candidate Notifications", "🏢 HR Alerts"],
                key="select_email_hist_type",
            )
        with f_status:
            status_filter = st.selectbox(
                "Delivery Status",
                ["All Statuses", "Delivered / Mock Sent", "Duplicate Safeguarded", "Failed"],
                key="select_email_hist_status",
            )
        with f_size:
            page_size = st.selectbox("Candidates / page", PAGE_SIZES, index=0, key="select_email_page_size")
        with f_reload:
            if st.button("↺", key="btn_reload_email_logs", help="Reload email history", width="stretch"):
                _load_logs.clear()
                st.rerun()

    return search_kw, type_filter, status_filter, page_size


def _filter_logs(logs: list, search_kw: str, type_filter: str, status_filter: str) -> list:
    out = logs
    sk = search_kw.strip().lower()
    if sk:
        out = [
            l for l in out
            if sk in (l.get("recipient_email") or "").lower()
            or sk in (l.get("candidate_name") or "").lower()
            or sk in (l.get("candidate_email") or "").lower()
            or sk in (l.get("subject") or "").lower()
            or sk in (l.get("body_preview") or "").lower()
        ]

    if type_filter == "👤 Candidate Notifications":
        out = [l for l in out if not _is_hr(l)]
    elif type_filter == "🏢 HR Alerts":
        out = [l for l in out if _is_hr(l)]

    if status_filter == "Delivered / Mock Sent":
        out = [l for l in out if l.get("status") in ("SENT", "MOCK_SENT")]
    elif status_filter == "Duplicate Safeguarded":
        out = [l for l in out if l.get("status") == "DUPLICATE"]
    elif status_filter == "Failed":
        out = [l for l in out if l.get("status") == "FAILED"]

    return out


def groupEmailsByCandidate(logs: list) -> list:
    """
    Group email logs by candidate_id.
    - Groups are keyed strictly on candidate_id (missing -> 'unassigned').
    - Inside each group:
      1. Sorted by type: 'Candidate Invitation' first, then 'HR Team Alert', then other types.
      2. Within the same type: latest email first (sent_at/created_at desc).
    - Groups are sorted by latest email timestamp (most recent activity first).
    - Returns empty list if logs is empty.
    """
    if not logs:
        return []

    buckets = defaultdict(list)
    for l in logs:
        cid = l.get("candidate_id")
        if cid is not None and str(cid).strip() != "":
            key = str(cid).strip()
        else:
            key = "unassigned"
        buckets[key].append(l)

    def _type_priority(log: dict) -> int:
        if not _is_hr(log):
            return 0  # Candidate Invitation first
        return 1      # HR Team Alert second

    def _time_key(log: dict) -> str:
        return str(log.get("sent_at") or log.get("created_at") or "")

    groups = []
    for key, items in buckets.items():
        # 1. Newest first within same type
        items = sorted(items, key=_time_key, reverse=True)
        # 2. Stable sort: Candidate Invitation first, HR Alert second
        items = sorted(items, key=_type_priority)

        cand_name = "Unassigned"
        if key != "unassigned":
            cand_name = next(
                (str(i.get("candidate_name")).strip() for i in items if i.get("candidate_name")),
                f"Candidate #{key}",
            )

        cand_email = next(
            (str(i.get("recipient_email")).strip() for i in items if not _is_hr(i) and i.get("recipient_email")),
            "",
        )
        if not cand_email:
            cand_email = next(
                (str(i.get("candidate_email")).strip() for i in items if i.get("candidate_email")),
                "",
            )

        latest_ts = max((_time_key(i) for i in items), default="")
        groups.append({
            "candidate_id": key if key != "unassigned" else None,
            "key": key,
            "name": cand_name,
            "email": cand_email,
            "latest": latest_ts,
            "logs": items,
        })

    # Sort groups by latest email timestamp (latest activity first)
    groups.sort(key=lambda g: g["latest"], reverse=True)
    return groups


# Alias for backward compatibility
_group_logs_by_candidate = groupEmailsByCandidate

def _render_history_item(log: dict, selected_id: Optional[int]):
    lid = log["id"]
    is_active = (lid == selected_id)
    t_label, t_bg, t_color = _type_badge(log)
    subject = log.get("subject") or "No Subject"
    recip = log.get("recipient_email") or "—"
    preview_snippet = log.get("body_preview") or "No preview snippet available."
    time_str = _fmt_time(log.get("sent_at"))

    active_border = "border: 2px solid #6366f1; background: #fcfdff; box-shadow: 0 4px 12px rgba(99,102,241,0.12);" if is_active else "border: 1px solid #e2e8f0; background: #ffffff;"

    html(f"""
        <div style="{active_border} border-radius:12px; padding:12px 14px; margin-bottom:10px; transition:all 0.15s ease;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px;">
                <div style="flex:1; min-width:0;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:3px;">
                        <span style="background:{t_bg};color:{t_color};font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:4px;">
                            {_esc(t_label)}
                        </span>
                        <span style="font-size:11px;color:#94a3b8;font-weight:600;">ID #{lid}</span>
                    </div>
                    <div style="font-size:13.5px;font-weight:800;color:#0f172a;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                        {_esc(subject)}
                    </div>
                    <div style="font-size:12px;color:#64748b;margin-top:2px;">
                        To: <b style="color:#1e293b;">{_esc(recip)}</b>
                    </div>
                    <div style="font-size:11.5px;color:#94a3b8;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-style:italic;">
                        💬 {_esc(preview_snippet)}
                    </div>
                </div>
                <div style="text-align:right; flex:none;">
                    {_status_pill(log.get('status', 'UNKNOWN'))}
                    <div style="font-size:11px;color:#94a3b8;margin-top:6px;">{_esc(time_str)}</div>
                </div>
            </div>
        </div>
    """)

    btn_label = "👁️ Viewing Content" if is_active else f"View Email Content #{lid}"
    if st.button(btn_label, key=f"btn_sel_log_{lid}", type="primary" if is_active else "secondary", width="stretch"):
        st.session_state["selected_preview_log_id"] = lid
        st.rerun()


def _render_preview_panel(active_log: Optional[dict]):
    if not active_log:
        html("""
            <div style="background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:40px;text-align:center;">
                <div style="font-size:36px;margin-bottom:8px;">📧</div>
                <div style="font-size:16px;font-weight:800;color:#0f172a;">Select an email from history</div>
                <div style="font-size:13px;color:#94a3b8;margin-top:4px;">
                    Click "View Email Content" on any entry on the left to inspect the message details and rendered HTML template.
                </div>
            </div>
        """)
        return

    lid = active_log["id"]
    t_label, t_bg, t_color = _type_badge(active_log)

    with st.container(key="card_email_viewer_pro"):
        # Header info
        html(f"""
            <div style="border-bottom:1px solid #e2e8f0;padding-bottom:14px;margin-bottom:14px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div style="display:flex;align-items:center;gap:8px;">
                        <span style="background:{t_bg};color:{t_color};font-size:11px;font-weight:700;padding:3px 8px;border-radius:6px;">
                            {_esc(t_label)}
                        </span>
                        <span style="font-size:12px;color:#64748b;">Transmission Log #{lid}</span>
                    </div>
                    {_status_pill(active_log.get('status', 'UNKNOWN'))}
                </div>

                <div style="font-size:16px;font-weight:800;color:#0f172a;margin-top:10px;line-height:1.3;">
                    {_esc(active_log.get('subject') or 'No Subject')}
                </div>

                <div style="display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:12.5px;margin-top:10px;background:#f8fafc;padding:10px 14px;border-radius:8px;border:1px solid #e2e8f0;">
                    <b style="color:#64748b;">Recipient:</b> <span style="color:#0f172a;font-weight:600;">{_esc(active_log.get('recipient_email') or '—')}</span>
                    <b style="color:#64748b;">Candidate:</b> <span style="color:#0f172a;font-weight:600;">{_esc(active_log.get('candidate_name') or '—')}</span>
                    <b style="color:#64748b;">Timestamp:</b> <span style="color:#0f172a;">{_esc(_fmt_time(active_log.get('sent_at')))}</span>
                    <b style="color:#64748b;">Preview:</b> <span style="color:#475569;">{_esc(active_log.get('body_preview') or '—')}</span>
                </div>
            </div>
        """)

        tab_render, tab_raw = st.tabs(["👁️  Rendered Email Template", "📄  Message Text Summary"])

        with tab_render:
            with st.spinner("Rendering email message..."):
                markup = _load_preview_html(lid)

            if markup:
                st.iframe(markup, height=540, width="stretch")
            else:
                html(f"""
                    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:18px;font-family:monospace;font-size:12.5px;color:#334155;white-space:pre-wrap;">
                        {_esc(active_log.get('body_preview') or 'No preview content available.')}
                    </div>
                """)

        with tab_raw:
            html(f"""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:16px;font-size:13px;color:#334155;line-height:1.6;">
                    <div style="font-weight:700;color:#0f172a;margin-bottom:6px;">Summary of Content Sent:</div>
                    <p style="margin:0 0 10px 0;">{_esc(active_log.get('body_preview') or 'Standard notification template.')}</p>
                    <div style="font-size:11.5px;color:#64748b;">
                        <b>Subject Line:</b> {_esc(active_log.get('subject'))}<br>
                        <b>Delivered To:</b> {_esc(active_log.get('recipient_email'))}<br>
                        <b>Reference Profile:</b> {_esc(active_log.get('candidate_name'))}
                    </div>
                </div>
            """)


def _render_history_section(raw_logs: list):
    """Renders the searchable, filterable transmission audit history and preview panel."""
    if not raw_logs:
        with st.container(key="card_email_empty_pro"):
            html("""
                <div style="text-align:center;padding:52px 20px;">
                    <div style="font-size:42px;margin-bottom:12px;">📭</div>
                    <div style="font-size:16px;font-weight:800;color:#0f172a;margin-bottom:4px;">No email transmissions recorded yet</div>
                    <div style="font-size:13px;color:#64748b;max-width:440px;margin:0 auto 16px;">
                        Screen candidates in <b>Batch CV Screening</b> or compose and dispatch messages using the <b>Email Composer</b> above.
                    </div>
                </div>
            """)
        return

    # Filter controls
    search_kw, type_filter, status_filter, page_size = _render_filters()

    # Track filter signature to reset pagination
    sig = (search_kw.strip().lower(), type_filter, status_filter, page_size)
    if st.session_state.get("email_filter_sig") != sig:
        st.session_state["email_filter_sig"] = sig
        st.session_state["email_page"] = 1

    filtered = _filter_logs(raw_logs, search_kw, type_filter, status_filter)
    groups = _group_logs_by_candidate(filtered)
    st.write("")

    # Manage active preview ID
    available_ids = [l["id"] for g in groups for l in g["logs"]]
    if st.session_state.get("selected_preview_log_id") not in available_ids:
        st.session_state["selected_preview_log_id"] = available_ids[0] if available_ids else None
    selected_id = st.session_state.get("selected_preview_log_id")

    col_hist, col_prev = st.columns([1.35, 1.25], gap="large")

    with col_hist:
        with st.container(key="card_email_history_roster"):
            c_title, c_dl = st.columns([2, 1.3], vertical_alignment="center")
            with c_title:
                html(f"""
                    <div style="display:flex;align-items:center;gap:8px;">
                        <div style="font-size:15px;font-weight:800;color:#0f172a;">Transmission History</div>
                        <span style="background:#eef2ff;color:#4f46e5;font-size:11.5px;font-weight:700;padding:3px 9px;border-radius:999px;">
                            {len(filtered)} Log{'s' if len(filtered) != 1 else ''}
                        </span>
                    </div>
                """)
            with c_dl:
                if filtered:
                    st.download_button(
                        "⬇ Export CSV",
                        data=_to_csv(filtered),
                        file_name="email_transmission_history.csv",
                        mime="text/csv",
                        key="btn_export_email_logs_pro",
                        width="stretch",
                    )
            if not filtered:
                html('<div style="text-align:center;padding:28px;color:#94a3b8;font-size:13px;">No email records match your search criteria.</div>')
            else:
                total_items = len(groups)          # candidates count
                total_pages = max(1, math.ceil(total_items / page_size))
                curr_page = min(max(1, st.session_state.get("email_page", 1)), total_pages)
                st.session_state["email_page"] = curr_page

                p_prev, p_info, p_next = st.columns([1, 2, 1], vertical_alignment="center")
                with p_prev:
                    if st.button("← Prev", key="btn_pg_prev_top", disabled=(curr_page <= 1), width="stretch"):
                        st.session_state["email_page"] = curr_page - 1
                        st.rerun()
                with p_info:
                    start_idx = (curr_page - 1) * page_size + 1
                    end_idx = min(curr_page * page_size, total_items)
                    html(f'<div style="text-align:center;font-size:12px;color:#64748b;">Candidates {start_idx}–{end_idx} of {total_items} · Page {curr_page}/{total_pages}</div>')
                with p_next:
                    if st.button("Next →", key="btn_pg_next_top", disabled=(curr_page >= total_pages), width="stretch"):
                        st.session_state["email_page"] = curr_page + 1
                        st.rerun()

                st.write("")
                start_offset = (curr_page - 1) * page_size
                for g in groups[start_offset:start_offset + page_size]:
                    n = len(g["logs"])
                    cand_email_display = f" ({g['email']})" if g["email"] else ""
                    badge_label = f"{n} email" if n == 1 else f"{n} emails"
                    label = f"👤 **{g['name']}**{cand_email_display} &nbsp;·&nbsp; {badge_label}"

                    with st.expander(label, expanded=True):
                        for log in g["logs"]:
                            _render_history_item(log, selected_id)

    with col_prev:
        active_log = next((l for l in raw_logs if l["id"] == selected_id), None) if selected_id else None
        _render_preview_panel(active_log)


def _render_composer_section(selected_job_id: Optional[int]):
    """AI Email Generator and Manual Email Composer Studio."""
    company_name = get_setting("company_name") or "TalentAI"
    hr_name = get_setting("recruiter_name") or "Recruitment Team"
    hr_email = get_setting("hr_digest_email") or ""

    cands = client.get_candidates(job_id=selected_job_id)
    if not cands:
        cands = client.get_candidates()

    if not cands:
        html("""
            <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:36px;text-align:center;">
                <div style="font-size:32px;margin-bottom:8px;">👥</div>
                <div style="font-size:15px;font-weight:700;color:#0f172a;">No Candidate Profiles Found</div>
                <div style="font-size:12.5px;color:#64748b;margin-top:4px;">
                    Please screen resumes in <b>Batch CV Screening</b> before composing personalized emails.
                </div>
            </div>
        """)
        return

    cand_map = {c["id"]: c for c in cands}
    cand_options = {
        c["id"]: f"{c.get('name', 'Candidate')} · {round(c.get('score') or 0)}% ({c.get('status', 'Review')})"
        for c in cands
    }

    email_types = [
        ("SHORTLISTED", "🟢 Shortlisted Candidate Invitation"),
        ("REJECTED", "🔴 Rejected Candidate Notice"),
        ("MANUAL_REVIEW", "🟡 Manual Review Alert (HR Notification)"),
        ("HR_NOTIFICATION", "🏢 HR Screening Summary Alert"),
    ]

    with st.container(key="card_email_composer_top"):
        c_cand, c_type = st.columns([1.5, 1.5])
        with c_cand:
            selected_cand_id = st.selectbox(
                "Target Candidate",
                options=list(cand_options.keys()),
                format_func=lambda cid: cand_options[cid],
                key="sel_composer_candidate_id",
            )
            target_cand = cand_map.get(selected_cand_id, cands[0])

        with c_type:
            selected_type = st.selectbox(
                "Email Type",
                options=[t[0] for t in email_types],
                format_func=lambda k: dict(email_types).get(k, k),
                key="sel_composer_email_type_val",
            )

        c_mode, c_btn = st.columns([1.7, 1.3], vertical_alignment="bottom")
        with c_mode:
            gen_mode = st.radio(
                "Email Generation Mode",
                ["🤖 AI Generated (Gemini)", "📝 Manual / Saved Template"],
                horizontal=True,
                key="radio_composer_mode_val",
            )

        # Track candidate or template type changes to load default if not yet populated
        state_key = f"comp_{selected_cand_id}_{selected_type}"
        if st.session_state.get("last_composer_state") != state_key:
            st.session_state["last_composer_state"] = state_key
            tmpl = client.get_email_template(selected_type)
            if tmpl:
                st.session_state["composer_subject"] = tmpl.get("subject", "")
                st.session_state["composer_body"] = tmpl.get("body", "")
            st.session_state["composer_ai_provider"] = None

        with c_btn:
            if "AI" in gen_mode:
                if st.button("✨ Generate with AI", key="btn_gen_ai_trigger", type="primary", width="stretch"):
                    with st.spinner("Gemini is tailoring personalized email..."):
                        ai_res = client.generate_ai_email(
                            candidate_id=selected_cand_id,
                            email_type=selected_type,
                            company_name=company_name,
                            hr_name=hr_name,
                        )
                    if ai_res:
                        st.session_state["composer_subject"] = ai_res.get("subject", "")
                        st.session_state["composer_body"] = ai_res.get("body", "")
                        st.session_state["composer_ai_provider"] = ai_res.get("ai_provider", "Gemini")
                        st.success(f"Generated via {ai_res.get('ai_provider')}")
                        st.rerun()
                    else:
                        st.error("AI generation failed. You can compose manually below.")
            else:
                if st.button("📂 Load Saved Template", key="btn_load_saved_trigger", width="stretch"):
                    tmpl = client.get_email_template(selected_type)
                    if tmpl:
                        st.session_state["composer_subject"] = tmpl.get("subject", "")
                        st.session_state["composer_body"] = tmpl.get("body", "")
                        st.session_state["composer_ai_provider"] = None
                        st.success(f"Loaded '{tmpl.get('name')}' template.")
                        st.rerun()

    # AI Provider Info Badge
    ai_prov = st.session_state.get("composer_ai_provider")
    if ai_prov:
        html(f"""
            <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:8px 12px;margin:10px 0 16px;display:flex;align-items:center;gap:8px;">
                <span style="font-size:14px;">✨</span>
                <span style="font-size:12px;font-weight:600;color:#1d4ed8;">AI Generated content active ({ai_prov}). You can review and edit all text below before dispatch.</span>
            </div>
        """)
    else:
        st.write("")

    # Side-by-side Editor and Live Preview
    col_edit, col_prev = st.columns([1.3, 1.2], gap="large")

    with col_edit:
        with st.container(key="card_email_editor_box"):
            html('<div style="font-size:14px;font-weight:700;color:#0f172a;margin-bottom:8px;">✍️ Email Content Editor</div>')

            subject_input = st.text_input(
                "Subject Line",
                value=st.session_state.get("composer_subject", ""),
                key="input_composer_subject_field",
            )
            st.session_state["composer_subject"] = subject_input

            html("""
                <div style="margin:6px 0 10px;padding:8px 10px;background:#f8fafc;border:1px solid #f1f5f9;border-radius:6px;font-size:11px;color:#64748b;line-height:1.5;">
                    <b>Dynamic Placeholders:</b>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{candidate_name}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{job_title}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{matching_score}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{technical_skills}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{experience}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{screening_reason}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{company_name}}</code>
                    <code style="background:#fff;padding:1px 4px;border:1px solid #e2e8f0;border-radius:3px;">{{hr_name}}</code>
                </div>
            """)

            body_input = st.text_area(
                "Email Body",
                value=st.session_state.get("composer_body", ""),
                height=300,
                key="input_composer_body_field",
            )
            st.session_state["composer_body"] = body_input

            # Action bar: Save Template, Restore Default, Send Test
            b1, b2, b3 = st.columns([1.1, 1.1, 1.4])
            with b1:
                if st.button("💾 Save Template", key="btn_save_tmpl_action", width="stretch"):
                    saved = client.save_email_template(
                        template_type=selected_type,
                        name=f"Custom {selected_type.title()} Template",
                        subject=subject_input,
                        body=body_input,
                    )
                    if saved:
                        st.success("Template saved as reusable default.")
            with b2:
                if st.button("↺ Reset Default", key="btn_reset_tmpl_action", width="stretch"):
                    restored = client.reset_email_template(selected_type)
                    if restored:
                        st.session_state["composer_subject"] = restored.get("subject", "")
                        st.session_state["composer_body"] = restored.get("body", "")
                        st.success("Restored factory default template.")
                        st.rerun()
            with b3:
                with st.popover("🧪 Send Test Email", width="stretch"):
                    st.markdown("**Dispatch Test Email**")
                    st.caption("Sends sandbox simulated email with `[TEST EMAIL]` banner.")
                    default_test_email = hr_email if ("HR" in selected_type and hr_email) else (target_cand.get("email") or "hr@example.com")
                    test_recip = st.text_input("Recipient", value=default_test_email, key="input_test_recip_pop")
                    if st.button("Send Test", key="btn_exec_test_send", type="secondary"):
                        with st.spinner("Dispatching test transmission..."):
                            t_res = client.send_test_email(
                                recipient_email=test_recip,
                                subject=subject_input,
                                body=body_input,
                                candidate_id=selected_cand_id,
                                company_name=company_name,
                                hr_name=hr_name,
                            )
                        if t_res:
                            st.success(f"Test email dispatched ({t_res.get('status')}) to {test_recip}!")
                            _load_logs.clear()
                        else:
                            st.error("Failed to dispatch test email.")

            st.write("")
            # Recruiter Approval & Authorization Box
            with st.container(key="card_composer_dispatch_bar"):
                c_conf, c_act = st.columns([1.8, 1.2], vertical_alignment="center")
                with c_conf:
                    dest_label = hr_email if ("HR" in selected_type and hr_email) else target_cand.get('email')
                    auth_checked = st.checkbox(
                        f"Authorize send to **{target_cand.get('name')}** (`{dest_label}`)",
                        value=False,
                        key=f"chk_auth_comp_send_{selected_cand_id}",
                    )
                    force_resend_checked = st.checkbox("Bypass duplicate guard", value=False, key="chk_comp_force_resend_flag")
                with c_act:
                    if st.button("🚀 Send Email", key="btn_exec_custom_send", type="primary", disabled=not auth_checked, width="stretch"):
                        with st.spinner(f"Sending email to {target_cand.get('name')}..."):
                            send_out = client.send_custom_email(
                                candidate_id=selected_cand_id,
                                email_type=selected_type,
                                subject=subject_input,
                                body=body_input,
                                force_resend=force_resend_checked,
                                company_name=company_name,
                                hr_name=hr_name,
                                recipient_email=(hr_email if "HR" in selected_type and hr_email else None),
                            )
                        if send_out:
                            if send_out.get("status") == "DUPLICATE_SKIPPED":
                                st.warning(send_out.get("message"))
                            else:
                                st.session_state["email_flash_msg"] = ("ok", send_out.get("message", "Email successfully dispatched!"))
                                _load_logs.clear()
                                st.rerun()
                        else:
                            st.error("Failed to send email. Ensure backend is running.")

    with col_prev:
        with st.container(key="card_email_live_preview_box"):
            cand_email_display = hr_email if ("HR" in selected_type and hr_email) else (target_cand.get('email') or 'No email provided')
            html(f"""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px 16px;margin-bottom:12px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div style="font-size:13px;font-weight:700;color:#0f172a;">📧 Live HTML Preview</div>
                        <span style="font-size:11px;color:#15803d;font-weight:700;background:#dcfce7;padding:2px 8px;border-radius:999px;">
                            Target: {target_cand.get('name')}
                        </span>
                    </div>
                    <div style="font-size:12px;color:#64748b;margin-top:4px;">
                        <b>Recipient:</b> <code>{cand_email_display}</code> &nbsp;|&nbsp;
                        <b>Score:</b> {round(target_cand.get('score') or 0)}%
                    </div>
                </div>
            """)

            prev_data = client.render_email_preview(
                candidate_id=selected_cand_id,
                subject=subject_input,
                body=body_input,
                company_name=company_name,
                hr_name=hr_name,
            )
            if prev_data:
                if prev_data.get("warnings"):
                    for w in prev_data["warnings"]:
                        st.warning(f"⚠️ {w}")
                st.iframe(prev_data.get("rendered_html", ""), height=540, width="stretch")
            else:
                st.caption("Enter subject and body to generate live preview.")


def render_email_manager(selected_job_id: int = None):
    # Flash message handling
    flash = st.session_state.pop("email_flash_msg", None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])

    _render_header()

    tab_compose, tab_pending, tab_history = st.tabs([
        "✍️ AI Generator & Email Composer",
        "📋 Pending Approvals Queue",
        "📨 Transmission Audit History",
    ])

    with tab_compose:
        _render_composer_section(selected_job_id)

    with tab_pending:
        _render_pending_approvals_card(selected_job_id)
        st.write("")
        _render_dispatch_card(selected_job_id)

    with tab_history:
        raw_logs = _load_logs(FETCH_LIMIT)
        _render_kpi_strip(raw_logs)
        st.write("")
        _render_history_section(raw_logs)


render = render_email_manager

