"""Candidate profile detail inspection card — Enterprise ATS Design."""
import html as pyhtml
import streamlit as st

try:
    from frontend.api_client import client
    from frontend.data import get_cached_candidates, clear_candidate_caches
    from frontend.utils import html
except ImportError:
    from api_client import client
    from data import get_cached_candidates, clear_candidate_caches
    from utils import html

_STATUS_META = {
    "Shortlisted":   {"color": "#15803d", "bg": "#dcfce7", "icon": "✅"},
    "Rejected":      {"color": "#b91c1c", "bg": "#fee2e2", "icon": "❌"},
    "Manual Review": {"color": "#b45309", "bg": "#fef3c7", "icon": "⚠️"},
}


def _pill(text, bg, color, icon=""):
    prefix = f"{icon} " if icon else ""
    return (
        f'<span style="background:{bg};color:{color};padding:4px 12px;'
        f'border-radius:999px;font-size:12px;font-weight:700;display:inline-flex;'
        f'align-items:center;gap:4px;">{prefix}{text}</span>'
    )


def _skill_badge(text, bg, color):
    return (
        f'<span style="background:{bg};color:{color};padding:4px 10px;border-radius:6px;'
        f'font-size:12px;font-weight:600;display:inline-block;margin:3px 4px 3px 0;'
        f'border:1px solid rgba(0,0,0,0.04);">{text}</span>'
    )


def render_candidate_detail(candidate: dict):
    cid = candidate.get("id")
    status = candidate.get("status", "Manual Review")
    score = int(float(candidate.get("score") or 0))
    meta = _STATUS_META.get(status, _STATUS_META["Manual Review"])

    score_color = "#15803d" if score >= 70 else ("#b45309" if score >= 45 else "#b91c1c")
    score_w = max(0, min(score, 100))

    raw_name = candidate.get("name") or "Unknown"
    name = pyhtml.escape(raw_name)
    email = pyhtml.escape(candidate.get("email") or "Not provided")
    phone = pyhtml.escape(candidate.get("phone") or "Not provided")
    fname = pyhtml.escape(candidate.get("filename") or "Resume document")
    ftype = pyhtml.escape((candidate.get("file_type") or "DOC").upper())
    ai_provider = pyhtml.escape(candidate.get("ai_provider") or "Gemini + Sentence-Transformers")
    analysis_status = pyhtml.escape(candidate.get("analysis_status") or "SUCCESS")
    email_status = pyhtml.escape(candidate.get("email_status") or "NOT_NOTIFIED")

    parts = raw_name.strip().split()
    initials = pyhtml.escape((parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper() if parts else "?")
    colors = ["#4f46e5", "#0284c7", "#059669", "#d97706", "#7c3aed", "#db2777"]
    bg_avatar = colors[sum(ord(c) for c in raw_name) % len(colors)]

    # ── Candidate Profile Header Box ─────────────────────────────────────────
    with st.container(key=f"card_cd_head_{cid}"):
        html(f"""
            <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.03);">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:16px;">
                    <div style="display:flex;align-items:center;gap:14px;">
                        <div style="width:52px;height:52px;border-radius:14px;background:{bg_avatar};color:#fff;font-size:18px;font-weight:800;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 10px rgba(0,0,0,0.12);flex:none;">
                            {initials}
                        </div>
                        <div>
                            <div style="display:flex;align-items:center;gap:8px;">
                                <div style="font-size:20px;font-weight:800;color:#0f172a;line-height:1.2;">{name}</div>
                                <span style="background:#f1f5f9;color:#475569;font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;border:1px solid #e2e8f0;">🤖 {ai_provider}</span>
                            </div>
                            <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;font-size:12px;color:#64748b;">
                                <span>📧 {email}</span>
                                <span>📱 {phone}</span>
                                <span style="background:#f1f5f9;color:#475569;padding:1px 6px;border-radius:4px;font-weight:600;">{ftype}</span>
                                <span style="background:#f8fafc;color:#6366f1;padding:1px 6px;border-radius:4px;font-weight:600;">Status: {email_status}</span>
                            </div>
                        </div>
                    </div>
                    <div style="text-align:right;flex:none;">
                        {_pill(status, meta['bg'], meta['color'], meta['icon'])}
                        <div style="font-size:30px;font-weight:800;color:{score_color};line-height:1;margin-top:6px;">
                            {score}<span style="font-size:15px;font-weight:600;">%</span>
                        </div>
                        <div style="font-size:10px;color:#94a3b8;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;margin-top:2px;">AI Match Score</div>
                    </div>
                </div>
                
                <div style="height:6px;background:#f1f5f9;border-radius:999px;margin-top:16px;overflow:hidden;">
                    <div style="width:{score_w}%;height:6px;background:{score_color};border-radius:999px;transition:width 0.4s ease;"></div>
                </div>

                <!-- Component Score Breakdown -->
                <div style="display:grid;grid-template-columns:repeat(5, 1fr);gap:10px;margin-top:14px;padding-top:14px;border-top:1px solid #f1f5f9;text-align:center;">
                    <div style="background:#f8fafc;padding:8px 6px;border-radius:8px;border:1px solid #f1f5f9;">
                        <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;">Skills (35%)</div>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;">{round(candidate.get('skills_score', 0))}%</div>
                    </div>
                    <div style="background:#f8fafc;padding:8px 6px;border-radius:8px;border:1px solid #f1f5f9;">
                        <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;">Experience (25%)</div>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;">{round(candidate.get('experience_score', 0))}%</div>
                    </div>
                    <div style="background:#f8fafc;padding:8px 6px;border-radius:8px;border:1px solid #f1f5f9;">
                        <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;">Projects (20%)</div>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;">{round(candidate.get('project_score', 0))}%</div>
                    </div>
                    <div style="background:#f8fafc;padding:8px 6px;border-radius:8px;border:1px solid #f1f5f9;">
                        <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;">Education (10%)</div>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;">{round(candidate.get('education_score', 0))}%</div>
                    </div>
                    <div style="background:#f8fafc;padding:8px 6px;border-radius:8px;border:1px solid #f1f5f9;">
                        <div style="font-size:10px;color:#64748b;font-weight:700;text-transform:uppercase;">Semantic (10%)</div>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;">{round(candidate.get('semantic_score', 0))}%</div>
                    </div>
                </div>
            </div>
        """)

    st.write("")

    # ── AI Reasoning Box (Structured & Human-Readable) ────────────────────────
    raw_reasoning = candidate.get("reasoning") or "No detailed AI justification recorded."
    
    # Parse rationale into structured sections without regex
    summary_text = raw_reasoning.strip()
    strengths_raw = ""
    gaps_raw = ""

    if "Strengths:" in summary_text:
        parts = summary_text.split("Strengths:", 1)
        summary_text = parts[0].strip()
        rem = parts[1].strip()
        if "Identified Gaps:" in rem:
            s_part, g_part = rem.split("Identified Gaps:", 1)
            strengths_raw = s_part.strip()
            gaps_raw = g_part.strip()
        else:
            strengths_raw = rem
    elif "Identified Gaps:" in summary_text:
        parts = summary_text.split("Identified Gaps:", 1)
        summary_text = parts[0].strip()
        gaps_raw = parts[1].strip()

    if summary_text.startswith("[AI Assessment]:"):
        summary_text = summary_text[len("[AI Assessment]:"):].strip()

    # Split strengths & gaps into clean individual points
    strength_items = []
    if strengths_raw:
        for item in strengths_raw.replace("•", ";").replace("\n", ";").split(";"):
            cleaned = item.strip(" .;,\t\r\n")
            if cleaned:
                strength_items.append(cleaned)

    gap_items = []
    if gaps_raw:
        for item in gaps_raw.replace("•", ";").replace("\n", ";").split(";"):
            cleaned = item.strip(" .;,\t\r\n")
            if cleaned:
                gap_items.append(cleaned)

    strengths_html = ""
    if strength_items:
        items_markup = "".join(
            f'<li style="margin-bottom:5px;line-height:1.5;">{pyhtml.escape(s)}</li>'
            for s in strength_items
        )
        strengths_html = f"""
        <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:12px 16px;margin-top:10px;">
            <div style="font-size:12px;font-weight:700;color:#15803d;display:flex;align-items:center;gap:6px;margin-bottom:6px;">
                <span>✨</span> <b>Candidate Strengths &amp; Highlights</b>
            </div>
            <ul style="margin:0;padding-left:18px;font-size:12.5px;color:#166534;">
                {items_markup}
            </ul>
        </div>
        """

    gaps_html = ""
    if gap_items:
        items_markup = "".join(
            f'<li style="margin-bottom:5px;line-height:1.5;">{pyhtml.escape(g)}</li>'
            for g in gap_items
        )
        gaps_html = f"""
        <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:12px 16px;margin-top:10px;">
            <div style="font-size:12px;font-weight:700;color:#b45309;display:flex;align-items:center;gap:6px;margin-bottom:6px;">
                <span>⚠️</span> <b>Areas for Recruiter Review &amp; Gaps</b>
            </div>
            <ul style="margin:0;padding-left:18px;font-size:12.5px;color:#92400e;">
                {items_markup}
            </ul>
        </div>
        """

    html(f"""
        <div style="background:#ffffff;border:1px solid #e2e8f0;border-left:4px solid #6366f1;border-radius:0 12px 12px 0;padding:16px 20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,0.03);">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                <div style="display:flex;align-items:center;gap:6px;font-size:12px;font-weight:800;color:#4f46e5;text-transform:uppercase;letter-spacing:0.05em;">
                    <span>🤖</span> AI Evaluation Rationale &amp; Summary
                </div>
                <span style="font-size:11px;color:#64748b;background:#f8fafc;padding:2px 8px;border-radius:999px;border:1px solid #e2e8f0;">
                    Structured Analysis
                </span>
            </div>
            <div style="font-size:13.5px;color:#1e293b;line-height:1.65;background:#f8fafc;border:1px solid #f1f5f9;border-radius:8px;padding:12px 14px;">
                {pyhtml.escape(summary_text)}
            </div>
            {strengths_html}
            {gaps_html}
        </div>
    """)

    # ── Detail Tabs (Skills / Background / Decision) ──────────────────────────
    tab_skills, tab_exp, tab_action = st.tabs([
        "🛠  Skills Matrix",
        "🎓  Background & Experience",
        "✏️  Recruiter Decision",
    ])

    with tab_skills:
        matched = candidate.get("matched_skills") or []
        missing = candidate.get("missing_skills") or []
        all_sk = candidate.get("skills") or []

        html('<div style="font-size:13px;font-weight:700;color:#0f172a;margin:8px 0 6px;">Core Match Breakdown</div>')
        c_sk1, c_sk2 = st.columns(2)
        with c_sk1:
            html('<div style="font-size:11px;font-weight:700;color:#15803d;text-transform:uppercase;margin-bottom:4px;">✅ Matched Skills</div>')
            if matched:
                html("".join(_skill_badge(s, "#dcfce7", "#15803d") for s in matched))
            else:
                html('<div style="font-size:12px;color:#94a3b8;">No direct core skills matched.</div>')

        with c_sk2:
            html('<div style="font-size:11px;font-weight:700;color:#b91c1c;text-transform:uppercase;margin-bottom:4px;">⚠️ Missing Required Skills</div>')
            if missing:
                html("".join(_skill_badge(s, "#fee2e2", "#b91c1c") for s in missing))
            else:
                html('<div style="font-size:12px;color:#15803d;font-weight:600;">Candidate possesses all core required skills!</div>')

        if all_sk:
            st.write("")
            html('<div style="font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;margin-bottom:4px;">📋 Additional Extracted Skills</div>')
            html("".join(_skill_badge(s, "#f1f5f9", "#475569") for s in all_sk))

    with tab_exp:
        edu_list = candidate.get("education") or []
        exp_list = candidate.get("experience") or []

        c_ed1, c_ed2 = st.columns(2)
        with c_ed1:
            html('<div style="font-size:12px;font-weight:700;color:#0f172a;margin-bottom:8px;">🎓 Education History</div>')
            if edu_list:
                for edu in edu_list:
                    clean_edu = str(edu).lstrip("•- \t\r\n")
                    html(f"""
                        <div style="background:#ffffff;border:1px solid #e2e8f0;border-left:3px solid #0284c7;border-radius:8px;padding:10px 14px;margin-bottom:8px;font-size:12.5px;color:#0f172a;font-weight:600;box-shadow:0 1px 2px rgba(0,0,0,0.02);">
                            🎓 {pyhtml.escape(clean_edu)}
                        </div>
                    """)
            else:
                html('<div style="font-size:12px;color:#94a3b8;padding:10px 14px;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;">No formal degree specified in resume.</div>')

        with c_ed2:
            html('<div style="font-size:12px;font-weight:700;color:#0f172a;margin-bottom:8px;">💼 Experience &amp; Projects</div>')
            if exp_list:
                for exp in exp_list[:5]:
                    role_title = ""
                    company_name = ""
                    duration_str = ""
                    detail_text = ""

                    if isinstance(exp, dict):
                        role_title = exp.get("role") or ""
                        company_name = exp.get("company") or ""
                        duration_str = exp.get("duration") or ""
                        detail_text = exp.get("summary") or exp.get("details") or exp.get("role_or_detail") or ""
                    else:
                        detail_text = str(exp)

                    header_line = ""
                    if role_title or company_name:
                        role_disp = f"<b>{pyhtml.escape(role_title)}</b>" if role_title else ""
                        comp_disp = f"<span style='color:#64748b;'> at {pyhtml.escape(company_name)}</span>" if company_name else ""
                        dur_badge = f"<span style='background:#eef2ff;color:#4f46e5;font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:999px;margin-left:8px;'>{pyhtml.escape(str(duration_str))}</span>" if duration_str else ""
                        header_line = f"<div style='font-size:13px;color:#0f172a;margin-bottom:4px;'>{role_disp}{comp_disp}{dur_badge}</div>"

                    clean_detail = detail_text.lstrip("•- \t\r\n")

                    html(f"""
                        <div style="background:#ffffff;border:1px solid #e2e8f0;border-left:3px solid #6366f1;border-radius:8px;padding:10px 14px;margin-bottom:8px;box-shadow:0 1px 2px rgba(0,0,0,0.02);">
                            {header_line}
                            <div style="font-size:12.5px;color:#334155;line-height:1.55;">
                                {pyhtml.escape(clean_detail)}
                            </div>
                        </div>
                    """)
            else:
                html('<div style="font-size:12px;color:#94a3b8;padding:10px 14px;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;">Experience extracted from summary section.</div>')

    with tab_action:
        html('<div style="font-size:13px;font-weight:700;color:#0f172a;margin:8px 0 4px;">Update Status &amp; Notes</div>')
        html('<div style="font-size:12px;color:#64748b;margin-bottom:12px;">Override the AI decision and record notes for your recruiting team.</div>')

        c_dec1, c_dec2 = st.columns([1.5, 2.5])
        with c_dec1:
            new_status = st.selectbox(
                "Candidate Status",
                ["Shortlisted", "Manual Review", "Rejected"],
                index=["Shortlisted", "Manual Review", "Rejected"].index(status) if status in ["Shortlisted", "Manual Review", "Rejected"] else 1,
                key=f"pro_status_select_{cid}",
            )
        with c_dec2:
            notes = st.text_input(
                "Recruiter Feedback / Notes",
                placeholder="e.g. Cleared phone screen, strong technical grasp...",
                key=f"pro_notes_input_{cid}",
            )

        if st.button("💾  Save Decision & Update Pipeline", key=f"btn_save_decision_{cid}", type="primary", width="stretch"):
            with st.spinner("Saving changes..."):
                ok = client.update_candidate_status(cid, new_status, notes)
            if ok:
                clear_candidate_caches()
                st.success(f"Candidate decision updated to **{new_status}**.")
                st.rerun()
            else:
                st.error("Could not update candidate status. Check backend connection.")

        st.write("")
        html('<hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0;">')
        html("""
            <div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:4px;">Recruitment Email Dispatch Authorization</div>
            <div style="font-size:12px;color:#64748b;margin-bottom:10px;">
                Explicit recruiter sign-off required to dispatch candidate invitations or HR team notifications.
            </div>
        """)

        col_app1, col_app2, col_app3 = st.columns([1, 1, 1.2])
        with col_app1:
            app_cand = st.checkbox("Invite Candidate", value=True, key=f"chk_cand_app_{cid}")
        with col_app2:
            app_hr = st.checkbox("Alert HR Team", value=True, key=f"chk_hr_app_{cid}")
        with col_app3:
            force_resend = st.checkbox("Bypass duplicate guard", value=False, key=f"chk_force_{cid}")

        if st.button("✉️  Authorize & Send Email Notification", key=f"btn_approve_send_{cid}", width="stretch"):
            with st.spinner("Authorizing email dispatch..."):
                res = client.approve_email(
                    candidate_id=cid,
                    approve_hr=app_hr,
                    approve_candidate=app_cand,
                    force_resend=force_resend,
                )
            if res:
                st.success(res.get("message", "Email notification dispatched successfully."))
                clear_candidate_caches()
                st.rerun()
            else:
                st.error("Could not dispatch notification. Check backend logs.")
