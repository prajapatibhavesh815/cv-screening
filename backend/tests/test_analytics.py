import pytest
from app.models.database import SessionLocal, JobDescriptionDB, CandidateDB, UploadAttemptDB
from app.models.schemas import CandidateStatus


def test_analytics_kpi_counts(client):
    """
    Test 8: Verify analytics KPI counts:
    - total_uploaded
    - total_processed
    - total_failed
    - pending_email_approvals
    - shortlisted, rejected, manual_review breakdown
    """
    db = SessionLocal()
    # Create test job
    job = JobDescriptionDB(
        title="Analytics Test Role",
        department="Data",
        required_skills_json='["Python"]',
        experience_years=2.0,
        education_requirements="BS",
        description_text="Analytics test role description",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Add upload attempts: 4 successful, 2 failed
    for i in range(4):
        db.add(UploadAttemptDB(job_id=job.id, filename=f"file_{i}.pdf", status="PROCESSED"))
    for i in range(2):
        db.add(UploadAttemptDB(job_id=job.id, filename=f"bad_file_{i}.pdf", status="FAILED", error_message="Corrupted"))

    # Add candidate records for this job
    # 2 shortlisted, 1 rejected, 1 manual review
    c1 = CandidateDB(job_id=job.id, filename="c1.pdf", file_type="pdf", file_path="c1.pdf", name="Cand 1", email="c1@test.com", status=CandidateStatus.SHORTLISTED.value, score=85.0, skills_json="[]", matched_skills_json="[]", missing_skills_json="[]", email_status="PENDING_APPROVAL")
    c2 = CandidateDB(job_id=job.id, filename="c2.pdf", file_type="pdf", file_path="c2.pdf", name="Cand 2", email="c2@test.com", status=CandidateStatus.SHORTLISTED.value, score=90.0, skills_json="[]", matched_skills_json="[]", missing_skills_json="[]", email_status="APPROVED")
    c3 = CandidateDB(job_id=job.id, filename="c3.pdf", file_type="pdf", file_path="c3.pdf", name="Cand 3", email="c3@test.com", status=CandidateStatus.REJECTED.value, score=20.0, skills_json="[]", matched_skills_json="[]", missing_skills_json="[]")
    c4 = CandidateDB(job_id=job.id, filename="c4.pdf", file_type="pdf", file_path="c4.pdf", name="Cand 4", email="c4@test.com", status=CandidateStatus.MANUAL_REVIEW.value, score=60.0, skills_json="[]", matched_skills_json="[]", missing_skills_json="[]")

    db.add_all([c1, c2, c3, c4])
    db.commit()
    target_job_id = job.id
    db.close()

    res = client.get(f"/api/analytics?job_id={target_job_id}")
    assert res.status_code == 200
    data = res.json()

    assert data["total_uploaded"] == 6  # 4 processed + 2 failed
    assert data["total_processed"] == 4
    assert data["total_failed"] == 2
    assert data["total_shortlisted"] == 2
    assert data["total_rejected"] == 1
    assert data["total_manual_review"] == 1
    assert data["pending_email_approvals"] == 1  # Only c1 is PENDING_APPROVAL
