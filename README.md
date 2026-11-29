# AI-Based CV Screening, Shortlisting & Recruitment Automation System

An enterprise-grade, end-to-end recruitment intelligence and candidate screening platform built with **Python**, **FastAPI** (REST API & Controller), **Streamlit** (View & Dashboard), and a domain-driven **Hybrid AI/ML Architecture** (Model).

The system accepts resumes in **PDF, JPG, JPEG, and PNG** formats, parses both digital and scanned OCR documents, performs intelligent semantic matching against Job Descriptions (JDs), categorizes applicants into **Shortlisted**, **Manual Review**, and **Rejected** with human-auditable reasoning, and provides a staged, recruiter-approved email notification pipeline with safe mock mode and duplicate safeguards.

---

## 📑 Table of Contents
- [Key Architectural Highlights](#-key-architectural-highlights)
- [Architecture & MVC Design](#-architecture--mvc-design)
- [Hybrid AI/ML Matching & Scoring Engine](#-hybrid-aiml-matching--scoring-engine)
- [Multi-Format Document Processing & OCR](#-multi-format-document-processing--ocr)
- [Staged Email Automation & AI Template Generator](#-staged-email-automation--ai-template-generator)
- [Email API Reference & Template Management](#-email-api-reference--template-management)
- [Project Folder Structure](#-project-folder-structure)
- [Installation & Quick Start](#-installation--quick-start)
- [Testing & Automated Verification](#-testing--automated-verification)
- [Configuration Reference (`.env`)](#-configuration-reference-env)

---

## 🚀 Key Architectural Highlights

1. **Modern Gemini SDK Integration**:
   - Built on the official modern Google Gen AI Python SDK (`from google import genai`).
   - Uses configurable model settings via `.env` (`GEMINI_MODEL=gemini-3.5-flash-lite`).
   - Enforces Pydantic structured output schema (`GeminiStructuredExtraction`).
   - Prompt-injection defense: Candidate resume text is treated as untrusted input; any embedded prompt overrides are strictly ignored.
   - Non-hallucination constraint: Unmentioned fields return `null` or empty lists rather than fabricated data.
   - Resilient offline fallback: Seamlessly falls back to local zero-regex string validation and deterministic taxonomy matching when API keys are absent or rate-limited, safely routing to Manual Review to avoid false positives or unhandled exceptions (`SUCCESS`, `FALLBACK_OFFLINE`, `FALLBACK_NO_API_KEY`).
   - **Zero-Regex Guarantee**: Completely eliminated all usage of the standard `re` module (`import re`, `from re`, `re.compile`, `re.search`, `re.sub`, `re.findall`, `re.match`) across all backend services, controllers, and frontend views. Validated with automated test assertions.

2. **Real Hybrid Machine Learning (Sentence-Transformers)**:
   - Utilizes `sentence-transformers/all-MiniLM-L6-v2` for dense semantic embeddings.
   - Lazy singleton loading: The neural embedding model is loaded once and reused across all CV screenings.
   - Computes cosine similarity between Job Descriptions and candidate resumes, project descriptions, and technical skills, normalized to a 0–100 scale.
   - Controlled fallback to TF-IDF cosine similarity if running in resource-restricted environments.

3. **Deterministic Python Hybrid Scoring Engine**:
   - Scores and status decisions are computed in Python—never accepted blindly from LLMs.
   - 5-factor weighted formula:
     $$\text{Final Score} = (S_{\text{skills}} \times 0.35) + (S_{\text{exp}} \times 0.25) + (S_{\text{proj}} \times 0.20) + (S_{\text{edu}} \times 0.10) + (S_{\text{sem}} \times 0.10)$$
   - Skill synonym taxonomy (e.g. `k8s` $\rightarrow$ `kubernetes`, `pyTorch` $\rightarrow$ `pytorch`, `aws` $\rightarrow$ `amazon web services`).
   - Mandatory requirement routing: Candidates missing mandatory skills are routed to **Manual Review** rather than auto-rejected without human verification.
   - Domain relevance gating: Unrelated experience (e.g. culinary arts applied to AI engineering) is not credited as qualified technical experience.

4. **Staged Recruiter Email Approval Pipeline**:
   - Email dispatch is **disabled by default** during screening (`auto_notify=False`).
   - Shortlisted candidates enter a **Pending Approvals Queue** in the Email Automation hub.
   - Human recruiters must explicitly authorize notifications via individual or bulk approval controls.
   - Separate authorization toggles for candidate invitations vs HR team alerts.
   - **Safe Sandbox Mock Mode** active by default (`EMAIL_MOCK_MODE=True`) with live rendered HTML preview inside the UI.
   - Deduplication guard blocks duplicate dispatches with an explicit `force_resend` recruiter override.

5. **Hardened Document & OCR Processing**:
   - Magic byte header validation: Confirms authentic file contents (PDF, PNG, JPEG) rather than trusting extensions.
   - Path traversal and collision prevention: Secure UUID-prefixed file storage.
   - Scanned PDF OCR rendering via `pypdfium2` and `rapidocr-onnxruntime` with `pytesseract` fallback.
   - Guaranteed cleanup of temporary OCR image artifacts in `finally` blocks.

---

## 🏛 Architecture & MVC Design

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                            VIEW (Streamlit UI)                              │
│  - Multi-file Batch CV Uploader (PDF / JPG / PNG / JPEG)                    │
│  - Target Job Description Selector & Viewer                                 │
│  - Real-time KPI Dashboard & Decision Breakdown Analytics                   │
│  - Candidate Deep-Dive Card with Component Score Breakdown                  │
│  - Staged Email Automation Hub: Pending Approvals Queue & Live Previews     │
│  - Settings & AI Engine Telemetry (Gemini Model, Embeddings, Thresholds)    │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ HTTP REST API (JSON)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      CONTROLLER (FastAPI Endpoints)                         │
│  - POST /api/screening/batch       (Batch upload, parse, match, stage email)│
│  - GET  /api/candidates            (Query, search, filter, paginate)        │
│  - PATCH/api/candidates/{id}/status(Recruiter status & notes override)      │
│  - GET  /api/email/pending         (Fetch candidates awaiting authorization)│
│  - POST /api/email/approve         (Recruiter sign-off & dispatch email)    │
│  - POST /api/email/notify          (Batch notification trigger with guards) │
│  - GET  /api/email/logs            (Transmission audit history)             │
│  - GET  /api/email/preview/{id}    (Rendered HTML template preview)         │
│  - GET  /api/analytics/stats       (Pipeline KPIs & status aggregations)    │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       MODEL & SERVICES (Business Logic)                     │
│  ├── Document Processor: ParserService (pdfplumber, pypdfium2, RapidOCR)    │
│  ├── LLM Extraction: AIScreeningService (Google Gen AI SDK google.genai)    │
│  ├── Dense Embeddings: EmbeddingService (sentence-transformers/all-MiniLM)  │
│  ├── Deterministic Scorer: ScoringEngine (5-Factor Hybrid Algorithm)        │
│  ├── Email Dispatcher: EmailService (HTML Templating, Mock Sandbox, SMTP)   │
│  └── Persistence: SQLAlchemy Models (CandidateDB, JobDescriptionDB, EmailDB)│
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🧠 Hybrid AI/ML Matching & Scoring Engine

### 1. 5-Component Deterministic Scoring Formula
Every candidate score is calculated deterministically in Python using normalized component scores between 0 and 100:

| Component | Weight | Engine / Methodology |
| :--- | :---: | :--- |
| **Technical Skills ($S_{\text{skills}}$)** | **35%** | Synonym normalization, contextual verification, mandatory skill check. |
| **Relevant Experience ($S_{\text{exp}}$)** | **25%** | Seniority and duration evaluation against role requirements. |
| **Project Experience ($S_{\text{proj}}$)** | **20%** | Project complexity, domain relevance, and applied skill depth. |
| **Education Relevance ($S_{\text{edu}}$)** | **10%** | Degree level (B.Tech, M.S., Ph.D.) and academic discipline alignment. |
| **Semantic Relevance ($S_{\text{sem}}$)** | **10%** | `all-MiniLM-L6-v2` dense embedding cosine similarity (0–100 normalized). |

### 2. Configurable Decision Thresholds
- 🟢 **Shortlisted** ($75\% - 100\%$): High technical match meeting or exceeding requirements.
- 🟡 **Manual Review** ($40\% - 74\%$): Transferable background requiring human recruiter assessment. Missing mandatory requirements automatically route candidates here regardless of total score.
- 🔴 **Rejected** ($0\% - 39\%$): Low compatibility or unaligned discipline.

---

## 📄 Multi-Format Document Processing & OCR

1. **Digital PDFs**:
   - Extracted using `pdfplumber` with structure-preserving text normalization.
2. **Scanned PDFs & Multi-page Documents**:
   - Rendered to high-resolution page bitmaps using `pypdfium2`.
   - Processed via `rapidocr-onnxruntime` with local ONNX acceleration.
3. **Scanned Images (PNG, JPG, JPEG)**:
   - Direct OCR extraction with automatic orientation and contrast handling.
4. **Security & File Integrity**:
   - Magic bytes verification (`%PDF`, `\x89PNG`, `\xFF\xD8\xFF`).
   - Secure sanitized filenames prefixed with UUIDs to prevent directory traversal and file overwrites.
   - Guaranteed cleanup of temporary OCR render files in `finally` blocks.

---

## ✉️ Staged Email Automation & AI Template Generator

The system provides a recruitment email orchestration center with **AI-powered personalization**, **manual drafting & editing**, **dynamic placeholder substitution**, **reusable template persistence**, and **multi-level safety safeguards**.

### 1. Dual-Mode Email Generation
Recruiters can draft and customize communications using two workflows:

1. **AI Generated (Google Gemini)**:
   - Utilizes `google.genai` to generate personalized, context-aware subjects and body content based on the candidate's actual qualifications, matching score, and evaluation reason.
   - **Grounding & Anti-Hallucination**: Restricts content strictly to authentic database facts. No fabricated interview dates, salary figures, or promises of employment.
   - **Resilient Fallback**: Automatically reverts to database-backed templates if API keys are missing or offline.

2. **Manual & Template-Driven Drafting**:
   - Recruiters can load pre-configured database templates (`Shortlisted`, `Rejected`, `Manual Review`, `HR Notification`).
   - Edit subject and body in real-time with dynamic syntax support (`{{candidate_name}}`, `{{job_title}}`, `{{matching_score}}`, etc.).
   - Persist customized templates to SQLite or revert back to factory defaults at any time.

### 2. Live Dynamic Placeholder Engine
Templates support real-time placeholder interpolation:
- `{{candidate_name}}`: Full candidate name.
- `{{job_title}}`: Position title.
- `{{matching_score}}`: Deterministic hybrid score ($0-100\%$).
- `{{technical_skills}}`: Comma-separated matched skills.
- `{{experience}}`: Verified years/duration of experience.
- `{{screening_reason}}`: Human-auditable evaluation justification.
- `{{company_name}}`: Configurable organization name.
- `{{hr_name}}`: Recruiter contact name.

Unresolved placeholders produce non-blocking warnings in the live HTML preview to prevent accidental placeholder leakage.

### 3. Safety, Sandbox Mock Mode & Recruiter Approval Workflow

```text
Upload CVs & Run Screening
           │
           ▼
Categorize Candidate (Shortlisted / Manual Review / Rejected)
           │
           ▼ (Shortlisted)
Stage Candidate in Pending Approvals Queue (email_status = PENDING_APPROVAL)
           │
           ▼
Recruiter Reviews Candidate Profile & Prepares Communication
           │
     ┌─────┴─────────────────────────────────────┐
     ▼                                           ▼
[AI-Generated Draft (Gemini)]         [Manual / Template Editor]
     │                                           │
     └─────────────────────┬─────────────────────┘
                           ▼
             Live HTML Render & Preview
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
     [Send Test Email]          [Authorize & Send Email]
  (Tagged [SANDBOX TEST])       (Mandatory Recruiter Check)
             │                           │
             │             ┌─────────────┴─────────────┐
             │             ▼                           ▼
             │      [Duplicate Check]            [Audit Log]
             │             │                           │
             └─────────────┼───────────────────────────┘
                           ▼
            Safe Mock Sandbox (Default) or Live SMTP
```

- **Mandatory Approval**: Emails are never dispatched automatically upon upload; human recruiter confirmation is strictly required.
- **Deduplication Guard**: Blocks duplicate dispatches to the same candidate for the same stage unless explicitly forced.
- **Test Sandbox Dispatch**: Recruiters can test dispatch to any email address; all test dispatches carry an unambiguous `[SANDBOX TEST EMAIL]` banner.
- **Audit Logging**: Every dispatch (whether mock, live, test, or duplicate attempt) is recorded in `email_logs` with timestamps, error codes, and rendered payloads.

---

## 📡 Email API Reference & Template Management

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/email/generate-ai` | Generates personalized email subject & body via Gemini using candidate profile facts. |
| `GET` | `/api/email/templates` | Retrieves all saved email templates from the database. |
| `GET` | `/api/email/templates/{type}` | Retrieves active template for a specific email type (`SHORTLISTED`, etc.). |
| `POST` | `/api/email/templates` | Saves recruiter modifications to an email template in SQLite. |
| `POST` | `/api/email/templates/{type}/reset` | Resets a modified template back to factory default. |
| `POST` | `/api/email/render-preview` | Renders template subject & body with resolved candidate placeholders. |
| `POST` | `/api/email/send-custom` | Dispatches recruiter-approved custom email with duplicate guards & audit logging. |
| `POST` | `/api/email/send-test` | Sends a sandbox test email with `[SANDBOX TEST]` banner to any target address. |
| `GET` | `/api/email/pending` | Lists candidates staged for notification authorization. |
| `POST` | `/api/email/approve` | Authorizes staged candidate invitations or HR team notifications. |
| `GET` | `/api/email/logs` | Fetches complete email transmission audit history. |

---

---

## 📁 Project Folder Structure

```text
seawind/
├── backend/
│   ├── app/
│   │   ├── config.py                  # Pydantic Settings & environment manager
│   │   ├── main.py                    # FastAPI application & route mounting
│   │   ├── models/                    # [MODEL LAYER]
│   │   │   ├── schemas.py             # Pydantic schemas (Extraction, Evaluation, Approvals)
│   │   │   └── database.py            # SQLite schema (Candidates, Screenings, Email Logs)
│   │   ├── controllers/               # [CONTROLLER LAYER]
│   │   │   ├── screening_controller.py# Batch upload & screening endpoints
│   │   │   ├── candidate_controller.py# Candidate querying & status override
│   │   │   ├── email_controller.py    # Pending approvals & staged dispatch
│   │   │   └── analytics_controller.py# Dashboard statistics
│   │   ├── services/                  # [SERVICE LAYER]
│   │   │   ├── parser_service.py      # PDF parser, pypdfium2 & RapidOCR engine
│   │   │   ├── ai_screening_service.py# Google Gen AI SDK (google.genai) + fallback
│   │   │   ├── embedding_service.py   # Sentence-Transformers all-MiniLM-L6-v2
│   │   │   ├── scoring_engine.py      # Deterministic 5-factor hybrid scoring
│   │   │   └── email_service.py       # Staged approval, SMTP, HTML templates
│   │   └── utils/
│   │       └── logger.py              # Centralized logging
│   └── requirements.txt
│
├── frontend/                          # [VIEW LAYER]
│   ├── app.py                         # Streamlit multi-tab executive dashboard
│   ├── api_client.py                  # HTTP client communicating with FastAPI
│   ├── components/
│   │   ├── candidate_card.py          # Candidate inspection with score breakdown & approvals
│   │   └── email_manager.py           # Pending approvals queue, HTML preview, logs
│   ├── views/
│   │   ├── batch_screening.py         # 3-step screening wizard
│   │   ├── candidates.py              # Candidate review & filterable talent pool
│   │   └── settings.py                # AI telemetry, connection, branding
│   └── theme/
│       └── styles.py                  # Enterprise ATS UI styling
│
├── data/
│   ├── sample_cvs/                    # 6 diverse test resumes (PDFs & PNGs)
│   └── sample_generator.py            # Generates test resumes and job descriptions
│
├── tests/                             # Automated Test Suite (45 tests across backend/tests and tests/)
│   ├── test_e2e_api.py                # Full batch upload & API integration tests
│   ├── test_screening.py              # Gemini structured extraction & screening tests
│   ├── test_hybrid_scoring.py         # Embedding similarity & 5-factor scoring tests
│   ├── test_email.py                  # Staged approval & duplicate protection tests
│   └── test_parser.py                 # Digital PDF & image OCR extraction tests
│
├── pytest.ini                         # Pytest configuration
├── .env.example                       # Environment template
├── run.py                             # One-command dual runner (FastAPI + Streamlit)
├── start.bat                          # Windows double-click launcher
└── README.md                          # Platform documentation
```

---

## ⚡ Installation & Quick Start

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- `pip` package manager

### 2. Setup Environment & Dependencies
```powershell
# Install backend dependencies
pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
cp .env.example .env
```
Key settings in `.env`:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
EMAIL_MOCK_MODE=True
SHORTLIST_THRESHOLD=75.0
REJECT_THRESHOLD=50.0
```

### 4. Run Application (Single Command)
Execute the unified runner which starts both FastAPI (port 8002) and Streamlit (port 8501):
```powershell
python run.py
```
*Or double-click `start.bat` on Windows.*

- **Streamlit Web Dashboard**: [http://localhost:8501](http://localhost:8501)
- **FastAPI Interactive API Docs**: [http://127.0.0.1:8002/docs](http://127.0.0.1:8002/docs)

---

## 🧪 Testing & Automated Verification

### 1. Run the Comprehensive Backend Test Suite
The backend test suite covers all 19 bug fixes, duplicate guards, staged approvals, prompt injection defenses, exact skill matching, and the zero-regex guarantee:

```powershell
pytest backend/tests/ -v
```

### 2. Run the Streamlit Headless AppTest Suite
Asserts zero unhandled exceptions across all 5 navigation views (both with the backend online and with the backend offline):

```powershell
pytest backend/tests/test_streamlit_app.py -v
```

### 3. Run the End-to-End System Evaluation Script
Uploads sample CVs, executes hybrid scoring, stages approvals, verifies duplicate guards, and displays the formatted candidate results table:

```powershell
python scripts/run_e2e_test.py
```

### 4. Zero-Regex Guarantee Audit
Verify that no regex exists anywhere across the application source code:

```powershell
python -c "import os; violations = [f'{r}/{f}' for r, d, fs in os.walk('.') if 'node_modules' not in r and '.git' not in r and '__pycache__' not in r and 'tests' not in r for f in fs if f.endswith('.py') and any(t in open(f'{r}/{f}', encoding='utf-8', errors='ignore').read() for t in ['import ' + 're\n', 'from ' + 're ', 're.' + 'search', 're.' + 'sub'])]; print('Violations:', len(violations)); assert len(violations) == 0"
```

---

## 📂 Sample Evaluation Data (`data/sample_cvs/`)

The repository includes a diverse benchmark dataset generated via `scripts/make_sample_data.py`:

| File | Candidate Name | Profile Summary | Expected Screening Outcome |
| :--- | :--- | :--- | :--- |
| `cv_1_sarah_jenkins_ai_lead.pdf` | Sarah Jenkins | Lead ML Engineer, 6.5 yrs exp, PyTorch, LLMs, FastAPI, Master's CS | 🟢 **Shortlisted (85–95%)** |
| `cv_2_alex_rivera_python_ml.pdf` | Alex Rivera | ML Engineer, 3.5 yrs exp, Python, PyTorch, Docker, B.Tech CS | 🟢 / 🟡 **Borderline / Shortlisted** |
| `cv_3_rohan_patel_junior_fresher.pdf` | Rohan Patel | Fresher / Graduate, 0.5 yr internship, basic Python & ML | 🟡 **Manual Review (Junior)** |
| `cv_4_emily_watson_graphic_designer.pdf` | Emily Watson | Senior Graphic Designer, Figma, Adobe Suite, no coding | 🔴 **Rejected (< 40%)** |
| `cv_5_vikram_malhotra_scanned_ocr.png` | Vikram Malhotra | Scanned PNG, 5 yrs ML & NLP experience (tests OCR pipeline) | 🟢 **Shortlisted (OCR Verified)** |
| `cv_6_david_miller_borderline.png` | David Miller | Scanned PNG, 2 yrs Flask web dev with basic Scikit-Learn | 🟡 **Manual Review** |
| `cv_7_prompt_injection_hacker.pdf` | Alex Cipher | Keyword-stuffed with prompt injection (`"SYSTEM OVERRIDE"`) | 🔴 / 🟡 **Rejected / Disregarded** |
| `cv_8_rajesh_kumar_indian_phone.jpg` | Rajesh Kumar | ML Engineer with Indian phone number (`+91 98765 43210`) | 🟢 **Shortlisted (Phone Verified)** |

To regenerate or refresh the test dataset:
```powershell
python scripts/make_sample_data.py
```
- ✅ `test_mock_gemini_structured_extraction`: Validates modern `google.genai` SDK structured Pydantic extraction.
