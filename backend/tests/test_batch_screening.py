import io
import pytest
from pathlib import Path

SAMPLE_CVS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "sample_cvs"


def test_batch_screening_robustness_mixed_files(client, mock_gemini_client):
    """
    Test 1: Batch with [good CV + blank image + fake pdf + empty file + .docx]
    Must return HTTP 200, save the valid CV, record errors/failures without crashing with HTTP 500.
    """
    # 1. Create a Job Role
    job_res = client.post("/api/screening/jobs", json={
        "title": "Machine Learning Engineer (Robustness Test)",
        "department": "Engineering",
        "required_skills": ["Python", "PyTorch", "NLP", "FastAPI"],
        "experience_years": 3.0,
        "education_requirements": "B.Tech/M.S. in Computer Science",
        "description_text": "Looking for ML Engineer with Python and PyTorch.",
    })
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # Read good CV
    good_cv_path = SAMPLE_CVS_DIR / "cv_1_sarah_jenkins_ai_lead.pdf"
    with open(good_cv_path, "rb") as f:
        good_cv_bytes = f.read()

    # Create dummy corrupt files
    empty_bytes = b""
    fake_pdf_bytes = b"%PDF-1.4\nCorrupt binary content without valid xref table"
    blank_png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    docx_bytes = b"PK\x03\x04Dummy docx file"

    files = [
        ("files", ("cv_1_sarah_jenkins_ai_lead.pdf", io.BytesIO(good_cv_bytes), "application/pdf")),
        ("files", ("empty_file.pdf", io.BytesIO(empty_bytes), "application/pdf")),
        ("files", ("fake_corrupt.pdf", io.BytesIO(fake_pdf_bytes), "application/pdf")),
        ("files", ("blank_pixel.png", io.BytesIO(blank_png_bytes), "image/png")),
        ("files", ("unsupported_doc.docx", io.BytesIO(docx_bytes), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
    ]

    res = client.post(
        "/api/screening/batch",
        data={"job_id": job_id, "auto_notify": "false"},
        files=files,
    )

    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()

    assert data["total_uploaded"] == 5
    # The valid CV must be processed
    assert data["total_processed"] >= 1
    # Errors must be recorded for corrupt / empty / unsupported files
    assert data["total_failed"] >= 1 or len(data.get("errors", [])) >= 1

    # Verify no unhandled HTTP 500 occurred
    cands_res = client.get(f"/api/candidates?job_id={job_id}")
    assert cands_res.status_code == 200
    candidates = cands_res.json()
    assert len(candidates) >= 1
    # Valid CV candidate is created
    assert any("Sarah" in (c.get("name") or "") for c in candidates)


def test_duplicate_cv_upload_skipped(client, mock_gemini_client):
    """
    Test 2: Duplicate CV upload (same content_hash) must be skipped,
    preventing duplicate candidate creation and duplicate processing.
    """
    job_res = client.post("/api/screening/jobs", json={
        "title": "Data Scientist (Duplicate Test)",
        "department": "Analytics",
        "required_skills": ["Python", "SQL"],
        "experience_years": 2.0,
        "education_requirements": "B.S. in CS",
        "description_text": "Data Scientist position.",
    })
    job_id = job_res.json()["id"]

    good_cv_path = SAMPLE_CVS_DIR / "cv_2_alex_rivera_python_ml.pdf"
    with open(good_cv_path, "rb") as f:
        cv_bytes = f.read()

    # First upload
    res1 = client.post(
        "/api/screening/batch",
        data={"job_id": job_id},
        files=[("files", ("cv_2_alex_rivera_python_ml.pdf", io.BytesIO(cv_bytes), "application/pdf"))],
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["total_processed"] == 1

    # Second upload of the identical file
    res2 = client.post(
        "/api/screening/batch",
        data={"job_id": job_id},
        files=[("files", ("cv_2_alex_rivera_renamed.pdf", io.BytesIO(cv_bytes), "application/pdf"))],
    )
    assert res2.status_code == 200
    d2 = res2.json()

    # Verify duplicate is skipped
    assert d2["total_processed"] == 0
    assert any("Duplicate" in err.get("error", "") for err in d2.get("errors", []))

    # Verify database still has exactly 1 candidate for this job
    cands = client.get(f"/api/candidates?job_id={job_id}").json()
    assert len(cands) == 1


def test_batch_never_sends_emails_automatically(client, mock_gemini_client):
    """
    Test 3: Batch screening must stage candidates in PENDING_APPROVAL and never
    auto-send emails without explicit recruiter approval.
    """
    job_res = client.post("/api/screening/jobs", json={
        "title": "AI Architect (Approval Safeguard)",
        "department": "AI",
        "required_skills": ["Python", "PyTorch"],
        "experience_years": 5.0,
        "education_requirements": "M.S. in CS",
        "description_text": "AI Architect role.",
    })
    job_id = job_res.json()["id"]

    good_cv_path = SAMPLE_CVS_DIR / "cv_1_sarah_jenkins_ai_lead.pdf"
    with open(good_cv_path, "rb") as f:
        cv_bytes = f.read()

    # Even with auto_notify="true", backend must respect staged review safeguard
    res = client.post(
        "/api/screening/batch",
        data={"job_id": job_id, "auto_notify": "true"},
        files=[("files", ("cv_1_sarah_jenkins_ai_lead.pdf", io.BytesIO(cv_bytes), "application/pdf"))],
    )
    assert res.status_code == 200

    # Verify candidate is staged in PENDING_APPROVAL
    cands = client.get(f"/api/candidates?job_id={job_id}").json()
    assert len(cands) == 1
    cand = cands[0]
    assert cand["email_approval_status"] == "PENDING_APPROVAL"
    assert cand["hr_notified"] == False
    assert cand["candidate_notified"] == False
