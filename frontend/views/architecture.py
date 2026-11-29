import streamlit as st


def render_architecture(selected_job_id=None, selected_job=None):
    """Render system architecture documentation and algorithm specifications."""
    with st.container(key="card_arch"):
        st.markdown(
            r"""
#### 1. System Architecture (MVC)
- **Model (FastAPI + SQLAlchemy + SQLite + Pydantic v2)**: Domain schemas for `Candidate`, `JobDescription`, `Evaluation`, `EmailLog`, and `UploadAttempt`, stored in SQLite with audit trails that prevent duplicate uploads and notifications.
- **View (Streamlit Dashboard)**: KPI metrics, multi-file batch uploader, candidate review, manual template editing, and HTML email previews.
- **Controller (FastAPI REST)**: Clean modular endpoints (`/api/screening`, `/api/candidates`, `/api/email`, `/api/analytics`, `/api/system`), served asynchronously by Uvicorn.

---

#### 2. Multi-Format Document Processing & OCR
- **Digital PDFs**: Extracted using `pdfplumber` and `pypdf`.
- **Mixed & Scanned PDFs / Images (JPG, PNG)**: Per-page digital text check. If page text < 30 characters, falls back to OCR via `rapidocr-onnxruntime` or `pytesseract`, capped at 15 pages (`MAX_OCR_PAGES = 15`) with image resizing to prevent CPU exhaustion.
- **Security & Integrity**: Document SHA-256 content hashing stops duplicate CV processing per job. Upload attempts are logged in `UploadAttemptDB`.

---

#### 3. Deterministic Hybrid Matching Logic (Evidence-Based AI)
$$\text{Matching Score} = (0.35 \times S_{\text{skills}}) + (0.25 \times S_{\text{exp}}) + (0.20 \times S_{\text{proj}}) + (0.10 \times S_{\text{edu}}) + (0.10 \times S_{\text{semantic}})$$

- **Technical Skills (35%)**: Gemini LLM extracts skills with verifiable textual evidence (`found=True` and non-empty `evidence`). Matched strictly against whole-token JD requirements to prevent false positives (e.g. Go, Java, R). If mandatory skills are defined in the JD, any missing mandatory skill routes the profile to Manual Review.
- **Relevant Experience (25%)**: Weighted combination of 60% quantitative tenure vs. JD required years + 40% qualitative role relevance evaluated by LLM. Experience years are strictly validated against candidate's total career timeline.
- **Project Experience (20%)**: Practical application, project domain complexity, and alignment with the role.
- **Education (10%)**: Degree level and relevant specialization matching.
- **Overall Semantic Relevance (10%)**: Dense embedding cosine similarity computed via `sentence-transformers/all-MiniLM-L6-v2`.

**Classification Thresholds & Safeguards**
- **Shortlisted ($\ge 75\%$)**: Strong alignment across all criteria with mandatory requirements met.
- **Manual Review ($40\% - 74\%$)**: Borderline candidates, unreadable documents, failed API calls, missing mandatory skills, or profiles with $>50\%$ missing required skills.
- **Rejected ($< 40\%$)**: Irrelevant profiles lacking fundamental prerequisites.
- **Zero Regex Guarantee**: The entire extraction and evaluation pipeline relies exclusively on typed Gemini Pydantic schemas and deterministic Python string parsing (`isdigit`, `isalnum`, slicing, set operations) — no `re` module anywhere.

---

#### 4. Email Automation & Safeguards
- **Human-in-the-Loop Review**: Batch CV screening stages shortlisted profiles in `PENDING_APPROVAL`. Emails are never auto-sent without explicit recruiter approval.
- **Scoped Deduplication**: HR digest notifications are scoped per candidate; candidate confirmation emails are scoped per `(recipient_email, job_id)`. Re-applying to different jobs is permitted, while duplicate dispatches are blocked. Failed dispatches can be safely retried.
- **Audit Logging**: Every outgoing email (subject, recipient, status, payload) is persisted in `EmailLogDB`.
- **Test / Mock Mode**: Safe testing mode enables email preview and verification without sending live external communications.
"""
        )


render = render_architecture
