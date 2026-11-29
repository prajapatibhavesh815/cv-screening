from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.database import get_db, CandidateDB, EmailLogDB, UploadAttemptDB
from app.models.schemas import DashboardStats, CandidateResponse, CandidateStatus

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Dashboard"])


@router.get("", response_model=DashboardStats)
@router.get("/stats", response_model=DashboardStats)
def get_dashboard_statistics(
    job_id: Optional[int] = Query(None, description="Optional job ID filter"),
    db: Session = Depends(get_db),
):
    """Provide real-time recruitment metrics for the dashboard."""
    query = db.query(CandidateDB)
    if job_id:
        query = query.filter(CandidateDB.job_id == job_id)

    # 1. Upload attempts & failed counts
    attempt_query = db.query(UploadAttemptDB)
    if job_id:
        attempt_query = attempt_query.filter(UploadAttemptDB.job_id == job_id)

    attempt_count = attempt_query.count()
    candidate_count = query.count()
    total_failed = attempt_query.filter(UploadAttemptDB.status == "FAILED").count()
    total_uploaded = max(attempt_count, candidate_count + total_failed)

    # 2. Processed candidates: successfully completed full AI/NLP analysis
    total_processed = query.filter(
        ~CandidateDB.analysis_status.in_(["UNREADABLE_DOCUMENT", "UNREADABLE_MANUAL_REVIEW"])
    ).count()

    shortlisted = query.filter(CandidateDB.status == CandidateStatus.SHORTLISTED.value).count()
    rejected = query.filter(CandidateDB.status == CandidateStatus.REJECTED.value).count()
    manual_review = query.filter(CandidateDB.status == CandidateStatus.MANUAL_REVIEW.value).count()

    # 3. Pending email approvals (Bug 10)
    pending_approvals = query.filter(
        CandidateDB.status == CandidateStatus.SHORTLISTED.value,
        CandidateDB.email_status.in_(["PENDING_APPROVAL", "PARTIALLY_DISPATCHED"]),
    ).count()

    avg_score_res = query.with_entities(func.avg(CandidateDB.score)).scalar()
    avg_score = round(float(avg_score_res), 1) if avg_score_res is not None else 0.0

    # 4. Email metrics scoped to job if requested
    email_query = db.query(EmailLogDB)
    if job_id:
        email_query = email_query.filter(EmailLogDB.job_id == job_id)

    hr_emails = email_query.filter(
        EmailLogDB.email_type == "HR_NOTIFICATION",
        EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
    ).count()

    cand_emails = email_query.filter(
        EmailLogDB.email_type == "CANDIDATE_CONFIRMATION",
        EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
    ).count()

    recent = query.order_by(CandidateDB.created_at.desc()).limit(10).all()

    return DashboardStats(
        total_uploaded=total_uploaded,
        total_processed=total_processed,
        total_shortlisted=shortlisted,
        total_rejected=rejected,
        total_manual_review=manual_review,
        total_failed=total_failed,
        average_score=avg_score,
        emails_sent_hr=hr_emails,
        emails_sent_candidates=cand_emails,
        pending_email_approvals=pending_approvals,
        recent_candidates=[CandidateResponse.model_validate(c) for c in recent],
    )
