"""Top bar: breadcrumb on row 1; title, interactive role switcher, + New button & status pill perfectly aligned on row 2."""
import html as _html
from typing import Optional

import streamlit as st

from frontend.api_client import client
from frontend.data import get_cached_jobs
from frontend.utils import html


@st.dialog("Create New Job Role", width="medium")
def show_create_job_dialog():
    st.caption("Define requirements for a new position to evaluate resumes against.")
    title = st.text_input("Job Title *", placeholder="e.g. Senior Backend Engineer", key="dlg_job_title")
    c1, c2 = st.columns(2)
    with c1:
        dept = st.text_input("Department", placeholder="Engineering", key="dlg_job_dept")
    with c2:
        exp = st.number_input("Min Experience (Yrs)", min_value=0.0, max_value=30.0, value=2.0, step=0.5, key="dlg_job_exp")
    skills = st.text_input("Required Skills", placeholder="Python, FastAPI, Docker, SQL", key="dlg_job_skills")
    mand_skills = st.text_input("Mandatory Skills (Must have, otherwise routes to Manual Review)", placeholder="e.g. Python, Machine Learning", key="dlg_job_mand_skills")
    desc = st.text_area("Job Description", height=90, placeholder="Key responsibilities and qualifications...", key="dlg_job_desc")
    
    if st.button("Create Role", key="btn_dlg_save_job", type="primary", width="stretch"):
        if not title.strip():
            st.error("Please enter a job title.")
            return
        skills_list = [s.strip() for s in skills.split(",") if s.strip()]
        mand_skills_list = [s.strip() for s in mand_skills.split(",") if s.strip()]
        created = client.create_job({
            "title": title.strip(),
            "department": dept.strip() or "General",
            "required_skills": skills_list,
            "mandatory_skills": mand_skills_list,
            "experience_years": float(exp),
            "education_requirements": "B.Tech / Bachelor or relevant",
            "description_text": desc.strip() or f"{title.strip()} position in {dept.strip() or 'our team'}.",
        })
        if created and isinstance(created, dict) and created.get("id"):
            get_cached_jobs.clear()
            st.session_state["selected_job_id"] = created["id"]
            st.rerun()
        else:
            st.error("Could not create job role. Check backend.")


def render_header(page: str, selected_job: Optional[dict] = None):
    """Draws the top bar and returns (selected_job_id, selected_job)."""
    jobs = get_cached_jobs()  # already warmed by sidebar's ensure_default_job()
    options = {j["id"]: j["title"] for j in jobs}
    ids = list(options.keys())

    stored = st.session_state.get("selected_job_id")
    if stored not in options and ids:
        stored = ids[0]
        st.session_state["selected_job_id"] = stored

    crumb = "Overview" if page in ["Dashboard", "Executive Dashboard"] else page
    display_page = "Dashboard" if page in ["Dashboard", "Executive Dashboard"] else page

    with st.container(key="topbar"):
        # Line 1: Breadcrumb
        html(f'<div class="crumb">Talent Platform &nbsp;/&nbsp; {_html.escape(crumb)}</div>')

        # Line 2: Dashboard title + Target Role Dropdown + JD Info Popover + New Button
        c_title, c_role, c_info, c_btn = st.columns([2.0, 3.2, 0.6, 0.9], vertical_alignment="center", gap="small")
        with c_title:
            html(f'<h1>{_html.escape(display_page)}</h1>')
        with c_role:
            if ids:
                default_idx = ids.index(stored) if stored in ids else 0
                selected_id = st.selectbox(
                    "Target Role",
                    options=ids,
                    index=default_idx,
                    format_func=lambda x: f"ROLE:  {options[x]}",
                    label_visibility="collapsed",
                    key="header_target_role",
                )
                if selected_id != stored:
                    st.session_state["selected_job_id"] = selected_id
                    st.rerun()
                job_id = selected_id
            else:
                job_id = None
            job = next((j for j in jobs if j["id"] == job_id), None)
        with c_info:
            if job:
                with st.popover("📄", help="View Job Requirements & Details", width="stretch"):
                    st.markdown(f"#### 📋 {job.get('title', 'Job Role')}")
                    st.markdown(f"**Department:** {job.get('department', 'General')} &nbsp;|&nbsp; **Exp:** {job.get('experience_years', 0)} yrs")
                    st.markdown(f"**Required Skills:** {', '.join(job.get('required_skills', [])) or 'None'}")
                    if job.get('mandatory_skills'):
                        st.markdown(f"**Mandatory Skills:** {', '.join(job.get('mandatory_skills', []))}")
                    st.markdown(f"**Education:** {job.get('education_requirements', 'Not specified')}")
                    st.text_area("Description", job.get("description_text", ""), height=110, disabled=True, label_visibility="collapsed")
            else:
                st.caption("")
        with c_btn:
            if st.button("＋ New", key="btn_hdr_new_job", type="secondary", help="Create New Job Role", width="stretch"):
                show_create_job_dialog()

    return job_id, job