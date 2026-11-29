import io
import pytest
from pathlib import Path
from app.models.database import SessionLocal, CandidateDB, EmailLogDB, JobDescriptionDB
from app.models.schemas import CandidateStatus

SAMPLE_CVS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "sample_cvs"


def test_approval_and_duplicate_guard(client, mock_gemini_client):
    """
    Test approval workflow:
    - Approve candidate -> dispatches notifications.
    - Second approve on same candidate -> returns DUPLICATE_SKIPPED, no double send.
    """
    job_res = client.post("/api/screening/jobs", json={
        "title": "Staff ML Engineer",
        "department": "Engineering",
        "required_skills": ["Python", "PyTorch"],
        "experience_years": 4.0,
        "education_requirements": "M.S.",
        "description_text": "Staff ML Engineer role.",
    })
    job_id = job_res.json()["id"]

    good_cv_path = SAMPLE_CVS_DIR / "cv_1_sarah_jenkins_ai_lead.pdf"
    with open(good_cv_path, "rb") as f:
        cv_bytes = f.read()

    client.post(
        "/api/screening/batch",
        data={"job_id": job_id},
        files=[("files", ("cv_1_sarah_jenkins_ai_lead.pdf", io.BytesIO(cv_bytes), "application/pdf"))],
    )

    cands = client.get(f"/api/candidates?job_id={job_id}").json()
    assert len(cands) >= 1
    cand_id = cands[0]["id"]

    # 1. First approval dispatch
    appr1 = client.post(f"/api/email/approve/{cand_id}")
    assert appr1.status_code == 200
    res1 = appr1.json()
    assert res1.get("status") in ["SENT", "APPROVED"]

    # Verify candidate marked notified
    cand_updated = client.get(f"/api/candidates/{cand_id}").json()
    assert cand_updated["hr_notified"] == True
    assert cand_updated["candidate_notified"] == True
    assert cand_updated["email_approval_status"] in ["APPROVED", "DISPATCHED"]

    # 2. Second approval dispatch -> Must return DUPLICATE_SKIPPED
    appr2 = client.post(f"/api/email/approve/{cand_id}")
    assert appr2.status_code == 200
    res2 = appr2.json()
    assert res2.get("status") == "DUPLICATE_SKIPPED"


def test_failed_email_can_be_retried(client, mock_gemini_client):
    """
    Verify that a FAILED email dispatch in EmailLogDB does NOT block retry.
    Only successful/SENT dispatches act as duplicate guards.
    """
    db = SessionLocal()
    job = JobDescriptionDB(
        title="Retry Role",
        department="AI",
        required_skills_json='["Python"]',
        experience_years=2.0,
        education_requirements="BS",
        description_text="Retry role description",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    cand = CandidateDB(
        job_id=job.id,
        filename="test_retry.pdf",
        file_type="application/pdf",
        file_path="data/uploads/test_retry.pdf",
        name="Retry Test Candidate",
        email="retry.candidate@example.com",
        phone="555-0199",
        status=CandidateStatus.SHORTLISTED.value,
        score=85.0,
        skills_json="[]",
        matched_skills_json="[]",
        missing_skills_json="[]",
        hr_notified=False,
        candidate_notified=False,
    )
    db.add(cand)
    db.commit()
    db.refresh(cand)

    # Insert a FAILED email log
    failed_log = EmailLogDB(
        candidate_id=cand.id,
        recipient_email=cand.email,
        email_type="CANDIDATE_SHORTLIST",
        subject="Test Shortlist",
        body_html="<p>Body html</p>",
        body_preview="Body preview",
        status="FAILED",
        job_id=job.id,
    )
    db.add(failed_log)
    db.commit()
    cand_id = cand.id
    db.close()

    # Dispatch custom email without force_resend -> Should succeed because prior was FAILED
    res = client.post("/api/email/send-custom", json={
        "candidate_id": cand_id,
        "email_type": "CANDIDATE_SHORTLIST",
        "subject": "Congratulations",
        "body": "You are shortlisted",
        "force_resend": False,
    })
    assert res.status_code == 200
    data = res.json()
    assert data.get("status") in ["SENT", "MOCK_SENT"]


def test_scoped_duplicate_checks_and_rejected_guard(client, mock_gemini_client):
    """
    Test 4:
    - HR email for two different candidates both succeed.
    - Same candidate email applying to different jobs is not blocked across jobs.
    - Rejected candidate cannot receive shortlist email unless force_resend=True.
    """
    db = SessionLocal()
    job1 = JobDescriptionDB(
        title="Scoped Role 1",
        department="Engineering",
        required_skills_json='["Python"]',
        experience_years=3.0,
        education_requirements="BS",
        description_text="Scoped Role 1 description",
    )
    job2 = JobDescriptionDB(
        title="Scoped Role 2",
        department="Engineering",
        required_skills_json='["Python"]',
        experience_years=3.0,
        education_requirements="BS",
        description_text="Scoped Role 2 description",
    )
    db.add_all([job1, job2])
    db.commit()
    db.refresh(job1)
    db.refresh(job2)

    cand_short = CandidateDB(
        job_id=job1.id,
        filename="alice.pdf",
        file_type="application/pdf",
        file_path="alice.pdf",
        name="Shortlisted Alice",
        email="alice@shared.com",
        status=CandidateStatus.SHORTLISTED.value,
        score=88.0,
        skills_json="[]",
        matched_skills_json="[]",
        missing_skills_json="[]",
    )
    cand_other = CandidateDB(
        job_id=job1.id,
        filename="bob.pdf",
        file_type="application/pdf",
        file_path="bob.pdf",
        name="Shortlisted Bob",
        email="bob@shared.com",
        status=CandidateStatus.SHORTLISTED.value,
        score=82.0,
        skills_json="[]",
        matched_skills_json="[]",
        missing_skills_json="[]",
    )
    cand_rejected = CandidateDB(
        job_id=job1.id,
        filename="charlie.pdf",
        file_type="application/pdf",
        file_path="charlie.pdf",
        name="Rejected Charlie",
        email="charlie@shared.com",
        status=CandidateStatus.REJECTED.value,
        score=25.0,
        skills_json="[]",
        matched_skills_json="[]",
        missing_skills_json="[]",
    )
    cand_alice_job2 = CandidateDB(
        job_id=job2.id,
        filename="alice_j2.pdf",
        file_type="application/pdf",
        file_path="alice_j2.pdf",
        name="Alice in Job 2",
        email="alice@shared.com",
        status=CandidateStatus.SHORTLISTED.value,
        score=90.0,
        skills_json="[]",
        matched_skills_json="[]",
        missing_skills_json="[]",
    )
    db.add_all([cand_short, cand_other, cand_rejected, cand_alice_job2])
    db.commit()
    db.refresh(cand_short)
    db.refresh(cand_other)
    db.refresh(cand_rejected)
    db.refresh(cand_alice_job2)

    id_short = cand_short.id
    id_other = cand_other.id
    id_rejected = cand_rejected.id
    id_alice_j2 = cand_alice_job2.id
    db.close()

    # 1. HR digest for cand_short
    res_hr1 = client.post("/api/email/send-custom", json={
        "candidate_id": id_short,
        "email_type": "HR_SCREENING_DIGEST",
        "subject": "HR Digest Alice",
        "body": "Alice review",
        "recipient_email": "hr@corp.com",
    })
    assert res_hr1.status_code == 200
    assert res_hr1.json().get("status") in ["SENT", "MOCK_SENT"]

    # 2. HR digest for cand_other (different candidate, same HR email) -> MUST NOT BE BLOCKED
    res_hr2 = client.post("/api/email/send-custom", json={
        "candidate_id": id_other,
        "email_type": "HR_SCREENING_DIGEST",
        "subject": "HR Digest Bob",
        "body": "Bob review",
        "recipient_email": "hr@corp.com",
    })
    assert res_hr2.status_code == 200
    assert res_hr2.json().get("status") in ["SENT", "MOCK_SENT"]

    # 3. Alice email for Job 1
    res_cand1 = client.post("/api/email/send-custom", json={
        "candidate_id": id_short,
        "email_type": "CANDIDATE_SHORTLIST",
        "subject": "Shortlisted for Job 1",
        "body": "Alice job 1",
    })
    assert res_cand1.status_code == 200
    assert res_cand1.json().get("status") in ["SENT", "MOCK_SENT"]

    # 4. Same Alice email applying to Job 2 -> MUST NOT BE BLOCKED
    res_cand2 = client.post("/api/email/send-custom", json={
        "candidate_id": id_alice_j2,
        "email_type": "CANDIDATE_SHORTLIST",
        "subject": "Shortlisted for Job 2",
        "body": "Alice job 2",
    })
    assert res_cand2.status_code == 200
    assert res_cand2.json().get("status") in ["SENT", "MOCK_SENT"]

    # 5. Rejected Charlie receives Shortlist email WITHOUT force_resend -> MUST BE BLOCKED
    res_rej_blocked = client.post("/api/email/send-custom", json={
        "candidate_id": id_rejected,
        "email_type": "CANDIDATE_SHORTLIST",
        "subject": "Shortlisted",
        "body": "Invalid shortlist",
        "force_resend": False,
    })
    assert res_rej_blocked.status_code == 400 or res_rej_blocked.json().get("status") == "BLOCKED"

    # 6. With force_resend=True, recruiter override is respected
    res_rej_forced = client.post("/api/email/send-custom", json={
        "candidate_id": id_rejected,
        "email_type": "CANDIDATE_SHORTLIST",
        "subject": "Shortlisted",
        "body": "Manual override shortlist",
        "force_resend": True,
    })
    assert res_rej_forced.status_code == 200
