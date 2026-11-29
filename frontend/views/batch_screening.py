"""Page: Batch CV Screening — 3-step flow (Upload → AI screening → Review)."""
import html as pyhtml
from typing import Optional

import streamlit as st

from frontend.api_client import client
from frontend.components.candidate_card import render_candidate_detail
from frontend.config import SAMPLE_CVS_DIR
from frontend.data import get_cached_analytics, clear_candidate_caches
from frontend.utils import html

ALLOWED = (".pdf", ".jpg", ".jpeg", ".png")


# ── Step indicator ────────────────────────────────────────────────────────────
def _steps(current: int = 1):
    def cls(n):
        return "bs-step bs-step-active" if n <= current else "bs-step"

    def circle(n):
        if n < current:
            return '<div class="bs-step-circle">✓</div>'
        if n == current:
            return f'<div class="bs-step-circle">{n}</div>'
        return f'<div class="bs-step-circle bs-step-circle-idle">{n}</div>'

    html(f"""
    <div class="bs-steps">
        <div class="{cls(1)}">
            {circle(1)}
            <div class="bs-step-body">
                <div class="bs-step-title">Upload resumes</div>
                <div class="bs-step-sub">Add candidate CVs</div>
            </div>
        </div>
        <div class="bs-step-line"></div>
        <div class="{cls(2)}">
            {circle(2)}
            <div class="bs-step-body">
                <div class="bs-step-title">AI screening</div>
                <div class="bs-step-sub">Match to job requirements</div>
            </div>
        </div>
        <div class="bs-step-line"></div>
        <div class="{cls(3)}">
            {circle(3)}
            <div class="bs-step-body">
                <div class="bs-step-title">Review candidates</div>
                <div class="bs-step-sub">Find your shortlist</div>
            </div>
        </div>
    </div>
    """)


# ── Screening-for bar ─────────────────────────────────────────────────────────
def _screening_for_bar(job, job_id):
    safe_title = pyhtml.escape(job['title']) if job else 'No role selected'
    with st.container(key="card_screening_for"):
        c_left, c_right = st.columns([3, 1], vertical_alignment="center")
        with c_left:
            html(f"""
                <div class="sf-label">SCREENING FOR</div>
                <div class="sf-role">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#6366f1"
                         stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
                         style="flex:none;">
                      <rect width="20" height="14" x="2" y="7" rx="2"/>
                      <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>
                    </svg>
                    {safe_title}
                </div>
                <div class="sf-hint">Select a role to match resumes against its requirements.</div>
            """)
        with c_right:
            if job:
                view = st.button("📄  View job requirements", key="btn_view_jd", width="stretch")
                if view:
                    st.session_state["show_jd"] = not st.session_state.get("show_jd", False)

    if st.session_state.get("show_jd") and job:
        with st.container(key="card_jd_detail"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**Skills:** {', '.join(job.get('required_skills', []))}")
                st.markdown(f"**Experience:** {job.get('experience_years')} years")
            with c2:
                st.markdown(f"**Department:** {job.get('department')}")
                st.markdown(f"**Education:** {job.get('education_requirements')}")
            st.text_area("Description", job.get("description_text", ""), height=90, disabled=True, label_visibility="collapsed")


# ── Upload + Sample side-by-side ──────────────────────────────────────────────
def _collect_files():
    col_up, col_preset = st.columns([3, 2], gap="medium")

    with col_up:
        with st.container(key="card_upload"):
            html("""
                <div class="bs-upload-title">Upload resumes</div>
                <div class="bs-upload-sub">Add the candidate CVs you'd like to screen for this role.</div>
            """)
            uploaded = st.file_uploader(
                "Drop PDFs or images here",
                type=["pdf", "jpg", "jpeg", "png"],
                accept_multiple_files=True,
                label_visibility="collapsed",
            )
            html("""
                <div class="bs-filetypes">PDF, JPG or PNG &nbsp;·&nbsp; Up to 25 MB per file</div>
                <div class="bs-privacy">🔒 Your resumes are securely processed and kept private.</div>
            """)

    with col_preset:
        with st.container(key="card_preset"):
            html("""
                <div class="bs-preset-header">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#6366f1"
                         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                    </svg>
                    <span class="bs-optional">OPTIONAL</span>
                </div>
                <div class="bs-preset-title">Try a sample screening</div>
                <div class="bs-preset-sub">Explore the workflow before adding your own candidates.</div>
                <div class="bs-chips">
                    <span class="bs-chip">Digital PDFs</span>
                    <span class="bs-chip">Fresher profile</span>
                    <span class="bs-chip">Irrelevant CV</span>
                    <span class="bs-chip">Scanned PNG · OCR</span>
                </div>
            """)
            load_samples = st.button("📂  Load sample CVs", key="btn_samples", type="secondary", width="stretch")

    # Persist samples across reruns or show message if missing (Bug 12)
    if load_samples:
        sample_files = [f for f in sorted(SAMPLE_CVS_DIR.glob("*.*")) if f.suffix.lower() in ALLOWED] if SAMPLE_CVS_DIR.exists() else []
        if sample_files:
            st.session_state["sample_files"] = [
                ("files", (f.name, f.read_bytes(), "application/octet-stream"))
                for f in sample_files
            ]
        else:
            st.warning("⚠️ No sample CVs found in data/sample_cvs/. Run 'python scripts/make_sample_data.py' to generate them.")

    if uploaded:
        st.session_state.pop("sample_files", None)
        return uploaded, [("files", (f.name, f.getvalue(), f.type or "application/octet-stream")) for f in uploaded]

    samples = st.session_state.get("sample_files") or []
    return None, samples


# ── Notify toggle row (Safeguard: Staged Approval) ───────────────────────────
def _notify_row():
    with st.container(key="card_notify"):
        c_chk, c_icon = st.columns([10, 1], vertical_alignment="center")
        with c_chk:
            html("""
                <div style="font-size:13px;font-weight:700;color:#0f172a;">
                    🛡️ Staged Email Approval (Human-in-the-Loop Safeguard)
                </div>
                <div class="notify-sub">
                    Shortlisted candidates are automatically staged in <b>Email Automation &rarr; Pending Approvals</b>.
                    Emails are never sent automatically during screening; explicit recruiter review is required.
                </div>
            """)
        with c_icon:
            html("""
                <div style="display:flex;justify-content:flex-end;">
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#94a3b8"
                       stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                    <rect width="20" height="16" x="2" y="4" rx="2"/>
                    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
                  </svg>
                </div>
            """)
    return False


# ── Bottom action bar ─────────────────────────────────────────────────────────
def _action_bar(files, job_id, uploaded_files):
    n = len(files)
    if uploaded_files:
        count_label = f"{len(uploaded_files)} resume{'s' if len(uploaded_files) != 1 else ''} added"
    elif n:
        count_label = f"{n} sample{'s' if n != 1 else ''} loaded"
    else:
        count_label = ""

    has_files = bool(files)

    with st.container(key="card_action_bar"):
        c_hint, c_count, c_btn = st.columns([3, 2, 2], vertical_alignment="center")
        with c_hint:
            if has_files:
                html('<div class="ab-ready">✅  Ready to screen</div>')
            else:
                html("""
                    <div class="ab-title">Ready when you are</div>
                    <div class="ab-sub">Upload resumes or load samples to begin.</div>
                """)
        with c_count:
            if count_label:
                html(f'<div class="ab-count">{count_label}</div>')
        with c_btn:
            start = st.button(
                "Start AI Screening  →",
                key="btn_start",
                type="primary",
                disabled=(not has_files or not job_id),
                width="stretch",
            )
    return start


# ── Results ───────────────────────────────────────────────────────────────────
def _show_results(result: dict):
    sp = result.get("shortlisted_count", 0)
    mr = result.get("manual_review_count", 0)
    rj = result.get("rejected_count", 0)
    tp = result.get("total_processed", 0)
    tf = result.get("failed_count", 0)
    ts = result.get("processing_time_seconds", 0)

    html(f"""
        <div class="result-banner">
            <div class="result-stat"><span class="rs-num rs-green">{sp}</span><span class="rs-label">Shortlisted</span></div>
            <div class="result-stat"><span class="rs-num rs-amber">{mr}</span><span class="rs-label">Manual Review</span></div>
            <div class="result-stat"><span class="rs-num rs-red">{rj}</span><span class="rs-label">Rejected</span></div>
            <div class="result-stat"><span class="rs-num rs-grey">{tp}</span><span class="rs-label">Processed</span></div>
            {f'<div class="result-stat"><span class="rs-num rs-red">{tf}</span><span class="rs-label">Failed</span></div>' if tf else ''}
            <div class="result-stat"><span class="rs-num rs-grey">{ts}s</span><span class="rs-label">Time</span></div>
        </div>
    """)

    errors = result.get("errors") or []
    if errors:
        with st.expander(f"⚠️ {len(errors)} File Processing Warnings/Errors", expanded=False):
            for err in errors:
                st.warning(f"**{err.get('filename', 'Unknown file')}**: {err.get('error', 'Processing failed')}")

    candidates = result.get("candidates", [])
    if not candidates:
        return

    html('<div class="section-title" style="margin:24px 0 12px;">Screening Results</div>')
    for c in candidates:
        s = c.get("status", "")
        icon = "🟢" if s == "Shortlisted" else ("🔴" if s == "Rejected" else "🟡")
        ai_tag = f" · {c.get('ai_provider', 'AI')}" if c.get('ai_provider') else ""
        with st.expander(f"{icon}  {c.get('name','Unknown')}  ·  {c.get('score',0)}%  —  {s}{ai_tag}"):
            render_candidate_detail(c)


# ── Flow helpers ──────────────────────────────────────────────────────────────
def _reset_flow():
    for k in ("bs_step", "bs_files", "bs_auto_email", "bs_result", "sample_files"):
        st.session_state.pop(k, None)


# ── Main render ───────────────────────────────────────────────────────────────
def render(job_id, job):
    step = st.session_state.get("bs_step", 1)

    html('<div class="bs-page-sub">Find your next great hire. Let AI handle the first review.</div>')
    _steps(step)
    st.write("")

    # ───────── STEP 1: Upload resumes ─────────
    if step == 1:
        _screening_for_bar(job, job_id)
        st.write("")
        uploaded_files, files = _collect_files()
        st.write("")
        auto_email = _notify_row()
        st.write("")
        start = _action_bar(files, job_id, uploaded_files)

        if start:
            st.session_state["bs_files"] = files
            st.session_state["bs_auto_email"] = auto_email
            st.session_state["bs_step"] = 2
            st.rerun()

    # ───────── STEP 2: AI screening (loader) ─────────
    elif step == 2:
        files = st.session_state.get("bs_files", [])

        if not files:
            st.session_state["bs_step"] = 1
            st.rerun()

        with st.container(key="card_screening_loader"):
            prog = st.progress(0)
            status_ph = st.empty()

            chunk_size = 5
            total_files = len(files)
            combined_result = None

            for i in range(0, total_files, chunk_size):
                chunk = files[i:i + chunk_size]
                pct = int((i / total_files) * 85) + 5
                prog.progress(pct)
                status_ph.info(f"🔍 Screening files {i+1} to {min(i+chunk_size, total_files)} of {total_files}...")

                res = client.upload_and_screen(job_id=job_id, files_data=chunk, auto_notify=False)
                if res:
                    if combined_result is None:
                        combined_result = res
                    else:
                        combined_result["total_uploaded"] += res.get("total_uploaded", 0)
                        combined_result["total_processed"] += res.get("total_processed", 0)
                        combined_result["shortlisted_count"] += res.get("shortlisted_count", 0)
                        combined_result["rejected_count"] += res.get("rejected_count", 0)
                        combined_result["manual_review_count"] += res.get("manual_review_count", 0)
                        combined_result["failed_count"] += res.get("failed_count", 0)
                        combined_result["skipped_count"] += res.get("skipped_count", 0)
                        combined_result["errors"].extend(res.get("errors", []))
                        combined_result["candidates"].extend(res.get("candidates", []))
                        combined_result["processing_time_seconds"] += res.get("processing_time_seconds", 0)
                else:
                    st.error(f"Screening chunk {i+1}..{min(i+chunk_size, total_files)} failed. Check backend connection.")
                    break

            prog.progress(100)

        if combined_result:
            clear_candidate_caches()
            st.session_state["bs_result"] = combined_result
            st.session_state["bs_step"] = 3
            st.rerun()
        else:
            status_ph.empty()
            prog.empty()
            st.error("Screening failed. Make sure the backend server is running on port 8002.")
            if st.button("← Back to upload", key="btn_back_upload"):
                st.session_state["bs_step"] = 1
                st.rerun()

    # ───────── STEP 3: Review candidates ─────────
    else:
        result = st.session_state.get("bs_result")
        if not result:
            st.session_state["bs_step"] = 1
            st.rerun()

        _show_results(result)
        st.write("")
        if st.button("＋  Screen more resumes", key="btn_new_screening", type="primary"):
            _reset_flow()
            st.rerun()