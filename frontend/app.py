"""Entry point: streamlit run frontend/app.py

Layout (React-style):
    frontend/
      app.py              <- this file: setup + router only
      config.py           <- paths, nav items
      state.py            <- session state + navigation
      data.py             <- cached backend calls
      utils.py            <- html() / svg() helpers
      theme/styles.py     <- all CSS
      components/         <- sidebar, header, cards (reusable pieces)
      views/              <- one file per page (NOT named "pages": Streamlit reserves that name)
"""
import sys
from pathlib import Path

_CURRENT_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _CURRENT_DIR.parent
for _p in (str(_ROOT_DIR), str(_CURRENT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st

# Must be the first Streamlit call
st.set_page_config(
    page_title="TalentAI | Enterprise ATS",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

from frontend.components.header import render_header
from frontend.components.sidebar import render_sidebar
from frontend.state import current_page, init_state, is_collapsed
from frontend.theme.styles import inject_css
from frontend.views import batch_screening, candidates, dashboard, email_automation, settings

# Page name (must match config.NAV_ITEMS) -> render function
PAGES = {
    "Dashboard": dashboard.render,
    "Executive Dashboard": dashboard.render,
    "Batch CV Screening": batch_screening.render,
    "Candidates Review": candidates.render,
    "Email Automation": email_automation.render,
    "Settings": settings.render,
}

init_state()
inject_css(collapsed=is_collapsed())

job_id, job = render_sidebar()
page = current_page()
hdr_job_id, hdr_job = render_header(page, job)
active_job_id = hdr_job_id or job_id
active_job = hdr_job or job
render_fn = PAGES.get(page, dashboard.render)
with st.spinner(f"Loading {page}..."):
    render_fn(active_job_id, active_job)
