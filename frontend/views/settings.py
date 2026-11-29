"""Page: Settings — connection, screening defaults, email & branding, data/cache, about.

Settings are saved to a small JSON file so they survive restarts, and mirrored
into st.session_state so other pages can read them:

    from settings import get_setting
    get_setting("company_name")          # e.g. for build_candidate_email(...)
    get_setting("default_page_size")     # e.g. index of the 'Per page' selectbox
"""
import os
import html as pyhtml
import json
import time
from pathlib import Path

import streamlit as st

from frontend.api_client import client
from frontend.utils import html

try:
    from frontend.data import get_cached_analytics, get_cached_candidates
except ImportError:  # keep page usable if names differ
    get_cached_analytics = get_cached_candidates = None

APP_VERSION = "1.0.0"
SETTINGS_FILE = Path(__file__).resolve().parent / ".ui_settings.json"
PAGE_SIZES = [10, 25, 50]

def is_valid_email(val: str) -> bool:
    v = val.strip()
    if not v or "@" not in v or v.startswith("@") or v.endswith("@") or " " in v:
        return False
    parts = v.split("@")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return False
    domain = parts[1]
    return "." in domain and not domain.startswith(".") and not domain.endswith(".")

DEFAULTS = {
    "auto_notify_default": False,     # Safe default: staged approval required
    "default_page_size": 10,          # Candidates / Email pages
    "notify_rejected": False,         # send rejection emails too
    "company_name": "Seawind Solution",
    "recruiter_name": "HR Team",
    "recruiter_email": "",
    "hr_digest_email": "",
}


# ── Settings store ────────────────────────────────────────────────────────────
def _load_from_disk() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_to_disk(data: dict) -> bool:
    try:
        SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except OSError:
        return False


def _init_settings():
    """Load once per session: defaults ← disk."""
    if st.session_state.get("_settings_loaded"):
        return
    merged = {**DEFAULTS, **{k: v for k, v in _load_from_disk().items() if k in DEFAULTS}}
    for k, v in merged.items():
        st.session_state[k] = v
    st.session_state["_settings_loaded"] = True


def get_setting(key: str):
    _init_settings()
    return st.session_state.get(key, DEFAULTS.get(key))


def _persist(new_values: dict) -> bool:
    for k, v in new_values.items():
        st.session_state[k] = v
    return _save_to_disk({k: st.session_state.get(k, DEFAULTS[k]) for k in DEFAULTS})


# ── UI helpers ────────────────────────────────────────────────────────────────
def _card_head(title: str, sub: str = ""):
    html(f"""
        <div class="panel-title">{title}</div>
        {f'<div class="panel-sub">{sub}</div>' if sub else ''}
    """)


def _pill(text: str, bg: str = "#eef2ff", color: str = "#4f46e5") -> str:
    return (f'<span style="background:{bg};color:{color};font-size:11.5px;font-weight:700;'
            f'padding:3px 10px;border-radius:999px;">{pyhtml.escape(text)}</span>')


def _clear_all_caches():
    st.cache_data.clear()


# ── Tabs ──────────────────────────────────────────────────────────────────────
def _tab_connection():
    with st.container(key="card_settings_backend"):
        start = time.perf_counter()
        online = bool(client.check_health())
        latency_ms = round((time.perf_counter() - start) * 1000)

        dot = "#10b981" if online else "#ef4444"
        label = "Backend Online" if online else "Backend Offline"
        sub = ("FastAPI server is reachable." if online
               else "Could not reach the backend. Start the FastAPI server on port 8002.")
        base_url = pyhtml.escape(str(getattr(client, "base_url", "") or "http://localhost:8002"))

        _card_head("Backend Connection", "Live status of the API this app talks to")
        c_info, c_btn = st.columns([4, 1], vertical_alignment="center")
        with c_info:
            html(f"""
                <div style="display:flex;align-items:center;gap:10px;margin-top:12px;">
                    <span style="width:10px;height:10px;border-radius:50%;background:{dot};
                                 box-shadow:0 0 8px {dot};display:inline-block;flex:none;"></span>
                    <span style="font-weight:700;color:#0f172a;font-size:14px;">{label}</span>
                    {_pill(f"{latency_ms} ms") if online else ""}
                </div>
                <div style="color:#64748b;font-size:12.5px;margin-top:4px;padding-left:20px;">{sub}</div>
                <div style="color:#94a3b8;font-size:12px;margin-top:10px;padding-left:20px;">
                    Endpoint: <code>{base_url}</code>
                </div>
            """)
        with c_btn:
            if st.button("↺  Re-check", key="btn_recheck", width="stretch"):
                st.rerun()


def _tab_ai_engine():
    with st.container(key="card_settings_ai_engine"):
        _card_head("AI & Machine Learning Engine", "Configuration for Gemini LLM, Sentence-Transformers embeddings, and hybrid scoring")
        
        sys_cfg = client.get_system_config() or {}
        gemini_configured = sys_cfg.get("gemini_configured", bool(os.getenv("GEMINI_API_KEY", "")))
        gemini_model = sys_cfg.get("gemini_model", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
        embed_model = sys_cfg.get("embedding_model", os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"))
        mock_mode = sys_cfg.get("email_mock_mode", os.getenv("EMAIL_MOCK_MODE", "True").lower() in ("true", "1", "yes"))

        c1, c2 = st.columns(2)
        with c1:
            key_status = "✅ Configured (Active)" if gemini_configured else "⚠️ Not Set (Offline String-Validation Fallback)"
            key_color = "#15803d" if gemini_configured else "#b45309"
            html(f"""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px;margin-bottom:12px;">
                    <div style="font-size:12px;font-weight:700;color:#4f46e5;text-transform:uppercase;">Gemini LLM Extraction</div>
                    <div style="font-size:14px;font-weight:700;color:#0f172a;margin-top:4px;">Model: <code>{pyhtml.escape(str(gemini_model))}</code></div>
                    <div style="font-size:12px;color:{key_color};font-weight:600;margin-top:4px;">API Key: {key_status}</div>
                </div>
            """)

        with c2:
            html(f"""
                <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px;margin-bottom:12px;">
                    <div style="font-size:12px;font-weight:700;color:#0284c7;text-transform:uppercase;">Semantic Embeddings</div>
                    <div style="font-size:14px;font-weight:700;color:#0f172a;margin-top:4px;">Model: <code>{pyhtml.escape(str(embed_model))}</code></div>
                    <div style="font-size:12px;color:#15803d;font-weight:600;margin-top:4px;">Architecture: Dense Cosine Similarity (0-100)</div>
                </div>
            """)

        st.write("")
        html("""
            <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;padding:16px;">
                <div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:8px;">⚖️ Hybrid Scoring Formula &amp; Decision Thresholds</div>
                <div style="font-size:12px;color:#475569;line-height:1.6;">
                    • <b>Technical Skills:</b> 35% (Mandatory requirements evaluated separately; missing mandatory &rarr; Manual Review)<br>
                    • <b>Relevant Experience:</b> 25% (Years, recency, and role alignment)<br>
                    • <b>Project Experience:</b> 20% (Domain complexity and project relevance)<br>
                    • <b>Education:</b> 10% (Degree &amp; specialization match)<br>
                    • <b>Overall Semantic Relevance:</b> 10% (Sentence-Transformers dense cosine embedding similarity)<br>
                </div>
                <div style="display:flex;gap:12px;margin-top:12px;">
                    <span style="background:#dcfce7;color:#15803d;padding:4px 10px;border-radius:6px;font-size:11.5px;font-weight:700;">🟢 Shortlisted: 75–100%</span>
                    <span style="background:#fef3c7;color:#b45309;padding:4px 10px;border-radius:6px;font-size:11.5px;font-weight:700;">🟡 Manual Review: 40–74%</span>
                    <span style="background:#fee2e2;color:#b91c1c;padding:4px 10px;border-radius:6px;font-size:11.5px;font-weight:700;">🔴 Rejected: 0–39%</span>
                </div>
            </div>
        """)


def _tab_screening():
    with st.container(key="card_settings_defaults"):
        _card_head("Screening Defaults", "Pre-applied on the Batch CV Screening and list pages")
        with st.form("form_screening_defaults", border=False):
            auto_notify = st.checkbox(
                "Notify shortlisted candidates and HR automatically after screening",
                value=bool(get_setting("auto_notify_default")),
            )
            notify_rejected = st.checkbox(
                "Also send a polite update email to rejected candidates",
                value=bool(get_setting("notify_rejected")),
                help="Off by default. Only candidates with an email address are contacted.",
            )
            cur = get_setting("default_page_size")
            page_size = st.selectbox(
                "Default rows per page (candidate & email lists)",
                PAGE_SIZES,
                index=PAGE_SIZES.index(cur) if cur in PAGE_SIZES else 0,
            )
            if st.form_submit_button("Save screening defaults", type="primary"):
                ok = _persist({
                    "auto_notify_default": auto_notify,
                    "notify_rejected": notify_rejected,
                    "default_page_size": page_size,
                })
                st.success("Saved." if ok else "Applied for this session (could not write settings file).")


def _tab_email():
    with st.container(key="card_settings_email"):
        _card_head("Email & Branding", "Used as sender details in candidate and HR emails")
        with st.form("form_email_branding", border=False):
            c1, c2 = st.columns(2)
            with c1:
                company = st.text_input("Company name", value=get_setting("company_name"),
                                        placeholder="e.g. Acme Corp")
                rec_name = st.text_input("Recruiter / signature name", value=get_setting("recruiter_name"))
            with c2:
                rec_email = st.text_input("Recruiter reply-to email", value=get_setting("recruiter_email"),
                                          placeholder="hr@company.com")
                hr_email = st.text_input("HR digest email", value=get_setting("hr_digest_email"),
                                         placeholder="hiring-team@company.com",
                                         help="Receives the screening summary after each batch.")
            if st.form_submit_button("Save email settings", type="primary"):
                bad = [lbl for lbl, v in (("Recruiter email", rec_email), ("HR digest email", hr_email))
                       if v.strip() and not is_valid_email(v)]
                if bad:
                    st.error("Invalid email format: " + ", ".join(bad))
                else:
                    ok = _persist({
                        "company_name": company.strip(),
                        "recruiter_name": rec_name.strip() or DEFAULTS["recruiter_name"],
                        "recruiter_email": rec_email.strip(),
                        "hr_digest_email": hr_email.strip(),
                    })
                    st.success("Saved." if ok else "Applied for this session (could not write settings file).")


def _tab_data():
    with st.container(key="card_settings_cache"):
        _card_head("Data & Cache",
                   "Job lists, analytics and candidates are cached to keep the UI fast. "
                   "Clear them if you need live data immediately.")
        html("""
            <div style="display:flex;gap:24px;flex-wrap:wrap;margin:8px 0 14px;">
                <div class="cache-item"><span class="cache-key">Jobs cache</span><span class="cache-val">5 min TTL</span></div>
                <div class="cache-item"><span class="cache-key">Analytics cache</span><span class="cache-val">60 s TTL</span></div>
                <div class="cache-item"><span class="cache-key">Candidates cache</span><span class="cache-val">30 s TTL</span></div>
                <div class="cache-item"><span class="cache-key">Email logs cache</span><span class="cache-val">30 s TTL</span></div>
            </div>
        """)
        c1, c2, c3 = st.columns(3)
        with c1:
            if get_cached_candidates and st.button("Refresh candidates", key="btn_clear_cands", width="stretch"):
                get_cached_candidates.clear()
                st.success("Candidates cache cleared.")
        with c2:
            if get_cached_analytics and st.button("Refresh analytics", key="btn_clear_analytics", width="stretch"):
                get_cached_analytics.clear()
                st.success("Analytics cache cleared.")
        with c3:
            if st.button("🗑  Clear all cache", key="btn_clear_cache", width="stretch"):
                _clear_all_caches()
                st.success("All cached data cleared.")

    st.write("")
    with st.container(key="card_settings_reset"):
        _card_head("Reset", "Fix a stuck screen or restore factory settings")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Reset screening flow", key="btn_reset_flow", width="stretch",
                         help="Clears an in-progress upload/screening session."):
                for k in ("bs_step", "bs_files", "bs_auto_email", "bs_result", "sample_files"):
                    st.session_state.pop(k, None)
                st.success("Screening flow reset.")
        with c2:
            if st.button("Restore default settings", key="btn_restore_defaults", width="stretch"):
                _persist(dict(DEFAULTS))
                st.rerun()


def _tab_about():
    with st.container(key="card_settings_about"):
        _card_head("About TalentAI", "Platform details and technology stack")
        html(f"""
            <div style="margin-top:10px;color:#64748b;font-size:13px;">
                Version <b style="color:#0f172a;">{APP_VERSION}</b> &nbsp;·&nbsp;
                AI-assisted screening. Recruiter-led decisions.
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:14px;">
                <div class="about-chip">FastAPI Backend</div>
                <div class="about-chip">RapidOCR</div>
                <div class="about-chip">Multi-factor AI Matching</div>
                <div class="about-chip">Streamlit Frontend</div>
                <div class="about-chip">SQLite / PostgreSQL</div>
            </div>
        """)


# ── Main ──────────────────────────────────────────────────────────────────────
def render(job_id=None, job=None):
    _init_settings()

    html("""
        <div style="margin-bottom:14px;">
            <div style="font-size:22px;font-weight:800;color:#0f172a;letter-spacing:-0.02em;">Settings</div>
            <div style="font-size:13px;color:#64748b;margin-top:2px;">
                Manage connection, screening behaviour, email branding and data.
            </div>
        </div>
    """)

    t1, t2, t3, t4, t5, t6 = st.tabs(["Connection", "AI & ML Engine", "Screening", "Email & Branding", "Data & Cache", "About"])
    with t1:
        _tab_connection()
    with t2:
        _tab_ai_engine()
    with t3:
        _tab_screening()
    with t4:
        _tab_email()
    with t5:
        _tab_data()
    with t6:
        _tab_about()