# AI-Based CV Screening, Shortlisting & Recruitment Automation System

An enterprise-grade recruitment intelligence platform built using **Python, FastAPI, Streamlit, Gemini AI, and Hybrid Machine Learning**.

The system automates resume screening, candidate information extraction, job description matching, candidate shortlisting, and recruiter-approved email notifications.

It supports PDF, JPG, JPEG, and PNG resumes, including scanned documents using OCR technology.

---

## 📑 Table of Contents

1. [Project Overview](#-project-overview)
2. [Key Features](#-key-features)
3. [Technology Stack](#-technology-stack)
4. [System Architecture](#-system-architecture)
5. [Hybrid AI/ML Matching & Scoring Engine](#-hybrid-aiml-matching--scoring-engine)
6. [Document Processing & OCR](#-document-processing--ocr)
7. [Email Automation System](#-email-automation-system)
8. [Email API Reference](#-email-api-reference)
9. [Project Folder Structure](#-project-folder-structure)
10. [Installation & Quick Start](#-installation--quick-start)
11. [Testing & Verification](#-testing--verification)
12. [Sample Evaluation Data](#-sample-evaluation-data)
13. [Environment Configuration](#-environment-configuration)

---

## 🚀 Project Overview

The AI-Based CV Screening System is designed to simplify and automate the recruitment process.

Recruiters can upload multiple resumes, provide job descriptions, and automatically evaluate candidates based on their technical skills, experience, education, projects, and semantic relevance.

The platform categorizes candidates into three categories:

- 🟢 **Shortlisted:** Candidates with a strong match.
- 🟡 **Manual Review:** Candidates requiring additional recruiter evaluation.
- 🔴 **Rejected:** Candidates with a low match against the job requirements.

The platform also provides an email automation system where recruiters can review, customize, approve, and send candidate notifications.

### Main Capabilities

- Bulk resume upload and processing.
- AI-powered candidate information extraction.
- PDF and image-based resume processing.
- OCR support for scanned documents.
- Hybrid Machine Learning-based matching.
- Weighted candidate scoring.
- Automated candidate categorization.
- Recruiter-controlled email automation.
- AI-generated email templates.
- Candidate analytics and reporting.
- Duplicate email protection and audit logs.

---

## ✨ Key Features

### 1. AI-Powered Resume Extraction

Uses the official Google Gen AI SDK (`google.genai`) to extract structured candidate information.

Extracted information includes:

- Candidate name and contact information.
- Email address and phone number.
- Technical and professional skills.
- Total years of experience.
- Educational qualifications.
- Previous employment details.
- Project descriptions.
- Certifications and relevant information.

**Additional capabilities:**

- Pydantic structured output validation.
- Prompt-injection protection.
- Non-hallucination constraints.
- Null or empty values for information not found.
- Offline fallback when Gemini API is unavailable or rate-limited.

### 2. Hybrid Machine Learning Matching

Uses Sentence-Transformers for semantic similarity between job descriptions and candidate profiles.

- Model: `sentence-transformers/all-MiniLM-L6-v2`
- Cosine similarity-based matching.
- Dense semantic embeddings.
- Lazy singleton model loading.
- TF-IDF fallback for resource-restricted environments.

### 3. Automated Candidate Shortlisting

Candidates are evaluated using a deterministic Python scoring engine.

The system considers:

- Technical skills.
- Relevant experience.
- Project experience.
- Educational qualifications.
- Semantic similarity.

Candidates receive a matching score between 0 and 100.

### 4. Recruiter Dashboard

The Streamlit dashboard provides:

- Multi-file CV upload.
- Job description management.
- Candidate listing and filtering.
- Candidate profile inspection.
- Matching score breakdown.
- Shortlisting and rejection management.
- Recruitment analytics.
- Email automation management.
- AI engine and configuration settings.

### 5. Email Automation

The email automation module provides:

- Gemini-powered email generation.
- Manual email drafting and editing.
- Reusable email templates.
- Dynamic placeholder replacement.
- HTML email previews.
- Individual and bulk approval.
- Test email functionality.
- Duplicate email protection.
- Email audit logs.

---

## 🛠 Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Frontend Framework | Streamlit |
| AI Integration | Google Gemini, Google Gen AI SDK |
| Machine Learning | Sentence-Transformers, Scikit-learn |
| Embedding Model | all-MiniLM-L6-v2 |
| Similarity Algorithm | Cosine Similarity |
| NLP | TF-IDF, Semantic Embeddings |
| Document Processing | pdfplumber, pypdfium2 |
| OCR | RapidOCR, pytesseract |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| API Communication | REST API, HTTP JSON |
| Email | SMTP, HTML Templates |
| Testing | Pytest |

---

## 🏛 System Architecture

The application follows an MVC-inspired, layered architecture.

```text
                  RECRUITER
                      |
                      |
              STREAMLIT FRONTEND
                  (VIEW)
                      |
                      |
                HTTP REST API
                      |
                      |
               FASTAPI BACKEND
                (CONTROLLER)
                      |
          +-----------+-----------+
          |           |           |
          |           |           |
      DOCUMENT       AI/ML       EMAIL
      PROCESSING     ENGINE      SERVICE
          |           |           |
          |           |           |
       PDF/OCR      GEMINI      SMTP
       PARSING      + ML       TEMPLATES
          |           |           |
          +-----------+-----------+
                      |
                      |
                SCORING ENGINE
                      |
                      |
                 SQLITE DB
                      |
                      |
              CANDIDATE RESULTS
```

### Architecture Components

**1. View Layer – Streamlit**

- Multi-file CV uploader.
- Job description selector.
- Candidate dashboard.
- Analytics and KPI reports.
- Candidate details and score breakdown.
- Email automation interface.
- Settings and AI engine telemetry.

**2. Controller Layer – FastAPI**

Handles REST API requests and application workflows.

Main endpoints include:

- Batch CV screening.
- Candidate management.
- Candidate status updates.
- Email approvals.
- Email notifications.
- Email logs.
- Analytics.

**3. Model & Service Layer**

Contains the main business logic:

- ParserService: PDF and image processing.
- AIScreeningService: Gemini-based information extraction.
- EmbeddingService: Semantic embeddings.
- ScoringEngine: Hybrid candidate scoring.
- EmailService: Email generation and dispatch.
- Database Models: Candidate, Job Description, Screening, and Email records.

---

## 🧠 Hybrid AI/ML Matching & Scoring Engine

The system uses a combination of AI-based information extraction, semantic similarity, and deterministic Python-based scoring.

### 1. Five-Factor Weighted Scoring Formula

Each candidate receives a normalized score between 0 and 100.

The final score is calculated using the following formula:

\[
\begin{aligned}
FinalScore ={}&
(S_{skills}\times0.35)\\
&+(S_{exp}\times0.25)\\
&+(S_{proj}\times0.20)\\
&+(S_{edu}\times0.10)\\
&+(S_{sem}\times0.10)
\end{aligned}
\]

### Scoring Components

| Component | Weight | Evaluation |
|---|---:|---|
| Technical Skills | 35% | Skill matching, normalization, mandatory requirements |
| Relevant Experience | 25% | Experience duration and seniority |
| Project Experience | 20% | Project complexity and domain relevance |
| Education | 10% | Degree and academic relevance |
| Semantic Relevance | 10% | Sentence-Transformers cosine similarity |

### 2. Semantic Similarity

The system uses:

`sentence-transformers/all-MiniLM-L6-v2`

Process:

1. Generate embeddings for the job description.
2. Generate embeddings for the candidate profile.
3. Calculate cosine similarity.
4. Normalize similarity into a 0–100 score.
5. Pass the semantic score to the final scoring engine.

### 3. Skill Normalization

The scoring engine supports skill synonyms and normalization.

Examples:

- `k8s` → `kubernetes`
- `pyTorch` → `pytorch`
- `aws` → `amazon web services`

This improves matching accuracy when candidates use different names for equivalent technologies.

### 4. Candidate Classification

| Matching Score | Candidate Status |
|---|---|
| 75–100% | 🟢 Shortlisted |
| 40–74% | 🟡 Manual Review |
| 0–39% | 🔴 Rejected |

**Important:**

- Candidates missing mandatory skills are routed to Manual Review.
- Final scores and decisions are calculated in Python.
- LLM-generated extraction results are not blindly accepted as final scores.
- Unrelated experience is not credited as relevant technical experience.

---

## 📄 Document Processing & OCR

The system supports multiple resume formats.

### Supported Formats

| Format | Processing Method |
|---|---|
| PDF | pdfplumber |
| Scanned PDF | pypdfium2 + RapidOCR |
| JPG | OCR |
| JPEG | OCR |
| PNG | OCR |

### Processing Workflow

```text
Resume Upload
     |
     v
File Validation
     |
     v
File Type Detection
     |
     +--------------------+
     |                    |
     v                    v
 Digital PDF          Scanned File
     |                    |
     v                    v
 pdfplumber          PDF Rendering
     |                    |
     |                    v
     |                 RapidOCR
     |                    |
     +--------------------+
              |
              v
       Extracted Text
              |
              v
        Gemini AI
              |
              v
     Structured Candidate
          Information
```

### Document Security

- Magic byte validation.
- PDF, PNG, and JPEG content verification.
- Secure UUID-prefixed file storage.
- Sanitized filenames.
- Path traversal protection.
- File collision prevention.
- Temporary OCR image cleanup.

OCR processing uses `rapidocr-onnxruntime` with `pytesseract` fallback.

---

## ✉️ Email Automation System

The platform includes a recruiter-controlled email automation workflow.

Emails are not automatically dispatched immediately after candidate screening.

Instead, shortlisted candidates enter a Pending Approvals Queue.

### 1. AI-Generated Emails

Uses Google Gemini to generate personalized email subjects and message bodies.

Generated emails are based on:

- Candidate profile.
- Matching score.
- Technical skills.
- Screening results.
- Evaluation reasons.

The generation process uses available candidate information to avoid fabricated interview dates, salary figures, or employment promises.

### 2. Manual Email Templates

Recruiters can:

- Select predefined templates.
- Edit email subjects.
- Customize email content.
- Preview rendered HTML emails.
- Save modified templates.
- Restore default templates.

Supported template categories:

- Shortlisted.
- Rejected.
- Manual Review.
- HR Notification.

### 3. Dynamic Email Placeholders

Templates support dynamic placeholder replacement.

| Placeholder | Description |
|---|---|
| `{{candidate_name}}` | Candidate full name |
| `{{job_title}}` | Job position |
| `{{matching_score}}` | Candidate matching score |
| `{{technical_skills}}` | Matched technical skills |
| `{{experience}}` | Candidate experience |
| `{{screening_reason}}` | Screening explanation |
| `{{company_name}}` | Organization name |
| `{{hr_name}}` | Recruiter name |

Unresolved placeholders generate warnings in the HTML preview.

### 4. Email Approval Workflow

```text
       Upload Resumes
             |
             v
       Run CV Screening
             |
             v
      Candidate Evaluation
             |
             v
    Shortlisted Candidates
             |
             v
    Pending Approval Queue
             |
             v
      Recruiter Review
             |
       +-----+------+
       |            |
       v            v
   AI Email      Manual Email
   Generation    Template
       |            |
       +-----+------+
             |
             v
       HTML Preview
             |
             v
       Recruiter Approval
             |
             v
       Duplicate Check
             |
             v
        Email Dispatch
             |
             v
         Audit Logs
```

### 5. Email Safety Features

- Email dispatch disabled by default during screening (`auto_notify=False`).
- Mock mode enabled by default (`EMAIL_MOCK_MODE=True`).
- Recruiter approval required before candidate notifications.
- Separate authorization for candidate invitations and HR notifications.
- Individual and bulk approval controls.
- Duplicate dispatch prevention.
- Optional `force_resend` override.
- Sandbox test emails with `[SANDBOX TEST EMAIL]` banner.
- Email audit logging.

---

## 📡 Email API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/email/generate-ai` | Generates personalized email using Gemini |
| GET | `/api/email/templates` | Retrieves saved email templates |
| GET | `/api/email/templates/{type}` | Retrieves a specific template |
| POST | `/api/email/templates` | Saves customized templates |
| POST | `/api/email/templates/{type}/reset` | Resets template to default |
| POST | `/api/email/render-preview` | Generates HTML email preview |
| POST | `/api/email/send-custom` | Sends recruiter-approved custom email |
| POST | `/api/email/send-test` | Sends sandbox test email |
| GET | `/api/email/pending` | Retrieves pending email approvals |
| POST | `/api/email/approve` | Approves candidate or HR notifications |
| GET | `/api/email/logs` | Retrieves email audit history |

### Main Application API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/screening/batch` | Uploads and screens multiple resumes |
| GET | `/api/candidates` | Retrieves and filters candidates |
| PATCH | `/api/candidates/{id}/status` | Updates candidate status |
| GET | `/api/analytics/stats` | Retrieves recruitment analytics |
| GET | `/api/email/pending` | Retrieves pending approvals |
| POST | `/api/email/approve` | Authorizes email dispatch |
| GET | `/api/email/logs` | Retrieves email logs |
| GET | `/api/email/preview/{id}` | Retrieves rendered email preview |

For complete API details, open the FastAPI Swagger documentation after starting the backend.

---

## 📁 Project Folder Structure

```text
seawind/
│
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py
│   │   │
│   │   ├── models/
│   │   │   ├── schemas.py
│   │   │   └── database.py
│   │   │
│   │   ├── controllers/
│   │   │   ├── screening_controller.py
│   │   │   ├── candidate_controller.py
│   │   │   ├── email_controller.py
│   │   │   └── analytics_controller.py
│   │   │
│   │   ├── services/
│   │   │   ├── parser_service.py
│   │   │   ├── ai_screening_service.py
│   │   │   ├── embedding_service.py
│   │   │   ├── scoring_engine.py
│   │   │   └── email_service.py
│   │   │
│   │   └── utils/
│   │       └── logger.py
│   │
│   └── requirements.txt
│
├── frontend/
│   ├── app.py
│   ├── api_client.py
│   │
│   ├── components/
│   │   ├── candidate_card.py
│   │   └── email_manager.py
│   │
│   ├── views/
│   │   ├── batch_screening.py
│   │   ├── candidates.py
│   │   └── settings.py
│   │
│   └── theme/
│       └── styles.py
│
├── data/
│   ├── sample_cvs/
│   └── sample_generator.py
│
├── tests/
│   ├── test_e2e_api.py
│   ├── test_screening.py
│   ├── test_hybrid_scoring.py
│   ├── test_email.py
│   └── test_parser.py
│
├── scripts/
│   ├── run_e2e_test.py
│   └── make_sample_data.py
│
├── pytest.ini
├── .env.example
└── README.md
```

---

## ⚡ Installation & Quick Start

### 1. Prerequisites

- Python 3.10+
- pip package manager
- Google Gemini API Key

### 2. Clone the Repository

```powershell
git clone https://github.com/prajapatibhavesh815/cv-screening.git

cd cv-screening
```

### 3. Setup Environment & Dependencies

Install backend dependencies:

```powershell
pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` in the project root directory.

```powershell
cp .env.example .env
```

Configure the following environment variables:

```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite

EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2

EMAIL_MOCK_MODE=True

SHORTLIST_THRESHOLD=75.0
REJECT_THRESHOLD=40.0
```

Replace `your_gemini_api_key_here` with your actual Gemini API key.

### 5. Run Application (Backend & Frontend Separately)

The application requires two separate terminals to run the backend and frontend services.

**Terminal 1: Start Backend (FastAPI)**

Open the first terminal from the project root directory:

```powershell
cd backend

uvicorn app.main:app --reload --port 8001
```

Backend URLs:

- API Base URL: http://localhost:8001
- Swagger Documentation: http://localhost:8001/docs

**Terminal 2: Start Frontend (Streamlit)**

Open a second terminal from the project root directory:

```powershell
cd frontend

streamlit run app.py
```

Frontend URL:

- Streamlit Dashboard: http://localhost:8501

**Important:**

1. Start the backend first.
2. Keep the backend terminal running.
3. Open another terminal and start the frontend.
4. Both services must remain running simultaneously.

---

## 🧪 Testing & Verification

### 1. Backend Test Suite

Run the backend automated tests:

```powershell
pytest backend/tests/ -v
```

The test suite covers screening, scoring, email approval, duplicate protection, and prompt-injection defenses.

### 2. Streamlit AppTest Suite

Run the Streamlit headless application tests:

```powershell
pytest backend/tests/test_streamlit_app.py -v
```

The tests validate the application's navigation views with the backend online and offline.

### 3. End-to-End System Evaluation

Run the end-to-end evaluation script:

```powershell
python scripts/run_e2e_test.py
```

This script evaluates:

- Sample CV uploads.
- Candidate information extraction.
- Hybrid scoring.
- Candidate classification.
- Email approval staging.
- Duplicate protection.
- Candidate result generation.

### 4. Zero-Regex Guarantee Audit

Run the following command to verify the absence of the standard Python `re` module usage in application source files:

```powershell
python -c "import os; violations = [f'{r}/{f}' for r, d, fs in os.walk('.') if 'node_modules' not in r and '.git' not in r and '__pycache__' not in r and 'tests' not in r for f in fs if f.endswith('.py') and any(t in open(f'{r}/{f}', encoding='utf-8', errors='ignore').read() for t in ['import ' + 're\n', 'from ' + 're ', 're.' + 'search', 're.' + 'sub'])]; print('Violations:', len(violations)); assert len(violations) == 0"
```

---

## 📂 Sample Evaluation Data

The project includes sample resumes for evaluating different candidate profiles and screening scenarios.

Sample data is stored in:

```text
data/
└── sample_cvs/
```

### Sample Candidate Dataset

| Sample CV | Candidate | Profile Summary | Expected Outcome |
|---|---|---|---|
| CV 1 | Sarah Jenkins | AI Lead, 6.5 years, PyTorch, LLMs, FastAPI, Master's CS | 🟢 Shortlisted |
| CV 2 | Alex Rivera | ML Engineer, 3.5 years, Python, PyTorch, Docker | 🟢 / 🟡 Borderline |
| CV 3 | Rohan Patel | Fresher, 0.5-year internship, Python and ML | 🟡 Manual Review |
| CV 4 | Emily Watson | Graphic Designer, Figma, Adobe Suite | 🔴 Rejected |
| CV 5 | Vikram Malhotra | Scanned PNG, 5 years ML and NLP experience | 🟢 Shortlisted |
| CV 6 | David Miller | Scanned PNG, 2 years Flask and basic Scikit-learn | 🟡 Manual Review |
| CV 7 | Alex Cipher | Prompt-injection and keyword-stuffed resume | 🔴 / 🟡 Rejected or Disregarded |
| CV 8 | Rajesh Kumar | ML Engineer with Indian phone number | 🟢 Shortlisted |

### Regenerate Sample Data

To regenerate the sample evaluation dataset:

```powershell
python scripts/make_sample_data.py
```

---

## ⚙️ Environment Configuration

| Variable | Description | Example |
|---|---|---|
| `GEMINI_API_KEY` | Google Gemini API key | Your API key |
| `GEMINI_MODEL` | Gemini model name | `gemini-3.5-flash-lite` |
| `EMBEDDING_MODEL_NAME` | Sentence-Transformers model | `sentence-transformers/all-MiniLM-L6-v2` |
| `EMAIL_MOCK_MODE` | Enables safe email mock mode | `True` |
| `SHORTLIST_THRESHOLD` | Shortlisting threshold | `75.0` |
| `REJECT_THRESHOLD` | Rejection threshold configuration | `50.0` |

**Security Note:**

- Never commit your actual `.env` file or API keys to GitHub.
- Keep sensitive credentials in environment variables.
- Use mock email mode when testing email functionality.

---

## 🔒 Security & Reliability

The system includes multiple safeguards:

- Resume file validation.
- Secure file storage.
- Prompt-injection defense.
- Structured AI output validation.
- Candidate information grounding.
- Deterministic scoring.
- Manual recruiter approval.
- Duplicate email protection.
- Sandbox email testing.
- Email audit logging.
- OCR temporary file cleanup.

---

## 🎯 Conclusion

The AI-Based CV Screening, Shortlisting & Recruitment Automation System combines Generative AI, Natural Language Processing, Machine Learning, OCR, and Python automation to streamline recruitment workflows.

It provides recruiters with an integrated platform to process resumes, extract candidate information, evaluate job compatibility, shortlist suitable candidates, and manage candidate communications through a controlled email automation workflow.

**Built With:** Python | FastAPI | Streamlit | Google Gemini | Sentence-Transformers | Scikit-learn | SQLite
