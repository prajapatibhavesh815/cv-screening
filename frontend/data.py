import streamlit as st
from typing import List, Dict, Any, Optional

try:
    from frontend.api_client import client
    from frontend.config import SAMPLE_JDS_DIR
except ImportError:
    from api_client import client
    from config import SAMPLE_JDS_DIR


# ------------------ Cache Management (Bug 7) ------------------
@st.cache_data(ttl=60, show_spinner=False)
def _fetch_cached_jobs_internal() -> List[Dict[str, Any]]:
    """Internal function that raises on empty/failed response to avoid caching backend downtime."""
    jobs = client.get_jobs()
    if not jobs:
        # Raising ensures Streamlit does not cache failures
        raise RuntimeError("No jobs retrieved or backend currently offline")
    return jobs


def get_cached_jobs() -> List[Dict[str, Any]]:
    """Cached list of all available job openings. Never caches failures."""
    try:
        return _fetch_cached_jobs_internal()
    except Exception:
        # Clear cache so next rerun tries again immediately once backend is up
        _fetch_cached_jobs_internal.clear()
        return []


@st.cache_data(ttl=30, show_spinner=False)
def _fetch_cached_analytics_internal(job_id: int):
    stats = client.get_analytics(job_id=job_id)
    if not stats:
        raise RuntimeError("Analytics unavailable or backend offline")
    return stats


def get_cached_analytics(job_id: int):
    """Cached analytics metrics for a specific job opening. Never caches failures."""
    try:
        return _fetch_cached_analytics_internal(job_id=job_id)
    except Exception:
        _fetch_cached_analytics_internal.clear()
        return None


@st.cache_data(ttl=15, show_spinner=False)
def _fetch_cached_candidates_internal(job_id=None, status=None, search=None):
    cands = client.get_candidates(job_id=job_id, status=status, search=search)
    return cands


def get_cached_candidates(job_id=None, status=None, search=None):
    """Cached candidate list."""
    try:
        return _fetch_cached_candidates_internal(job_id=job_id, status=status, search=search)
    except Exception:
        _fetch_cached_candidates_internal.clear()
        return []


def clear_candidate_caches():
    """Clear candidate and analytics caches after screening, status update, or email approval."""
    try:
        _fetch_cached_candidates_internal.clear()
        _fetch_cached_analytics_internal.clear()
    except Exception:
        pass


def clear_all_caches():
    """Clear all Streamlit data caches."""
    try:
        _fetch_cached_jobs_internal.clear()
        _fetch_cached_candidates_internal.clear()
        _fetch_cached_analytics_internal.clear()
    except Exception:
        pass


def ensure_default_job():
    """Ensure at least one sample job exists in the backend DB."""
    jobs = get_cached_jobs()
    if not jobs:
        # Check backend direct call
        direct_jobs = client.get_jobs()
        if direct_jobs:
            return direct_jobs
        jd_file = SAMPLE_JDS_DIR / "ai_ml_engineer_jd.txt"
        if jd_file.exists():
            desc = jd_file.read_text(encoding="utf-8")
            created = client.create_job({
                "title": "Senior AI/ML Engineer",
                "department": "Artificial Intelligence & Automation",
                "required_skills": ["Python", "Machine Learning", "NLP", "PyTorch", "FastAPI", "Docker", "LLM", "AWS"],
                "mandatory_skills": ["Python", "Machine Learning"],
                "experience_years": 4.0,
                "education_requirements": "Bachelor's or Master's in Computer Science",
                "description_text": desc,
            })
            if created:
                clear_all_caches()
                jobs = get_cached_jobs()
    return jobs or []
