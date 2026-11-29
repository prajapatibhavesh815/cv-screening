from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.database import get_db, CandidateDB, JobDescriptionDB
from app.models.schemas import (
    CandidateResponse,
    CandidateStatusUpdate,
    CandidateStatus,
)
from app.services.email_service import dispatch_candidate_notifications
from app.utils.logger import get_logger

logger = get_logger("candidate_controller")
router = APIRouter(prefix="/api/candidates", tags=["Candidates"])


@router.get("", response_model=List[CandidateResponse])
def get_candidates(
    job_id: Optional[int] = Query(None, description="Filter by Job ID"),
    status: Optional[str] = Query(None, description="Filter by status (Shortlisted, Rejected, Manual Review)"),
    search: Optional[str] = Query(None, description="Search candidate name, email, or skills"),
    db: Session = Depends(get_db),
):
    """Retrieve candidates with optional filtering by job, status, or keyword search."""
    query = db.query(CandidateDB)

    if job_id:
        query = query.filter(CandidateDB.job_id == job_id)
    if status:
        query = query.filter(CandidateDB.status == status)
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                CandidateDB.name.ilike(search_pattern),
                CandidateDB.email.ilike(search_pattern),
                CandidateDB.skills_json.ilike(search_pattern),
                CandidateDB.matched_skills_json.ilike(search_pattern),
            )
        )

    return query.order_by(CandidateDB.score.desc()).all()


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Get complete candidate profile details by ID."""
    candidate = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


@router.patch("/{candidate_id}/status", response_model=CandidateResponse)
def update_candidate_status(
    candidate_id: int,
    status_update: CandidateStatusUpdate,
    db: Session = Depends(get_db),
):
    """
    Allow recruitment team to manually override candidate status (e.g. promoting Manual Review to Shortlisted).
    If promoted to Shortlisted, automatically triggers email dispatch if not previously sent.
    """
    candidate = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    old_status = candidate.status
    candidate.status = status_update.status.value
    if status_update.notes:
        candidate.reasoning = f"{candidate.reasoning} [Manual Update]: {status_update.notes}"

    db.commit()
    db.refresh(candidate)

    # If newly shortlisted, queue for approval rather than auto-dispatching without confirmation
    if candidate.status == CandidateStatus.SHORTLISTED.value and old_status != CandidateStatus.SHORTLISTED.value:
        candidate.email_status = "PENDING_APPROVAL"
        candidate.candidate_approved = False
        candidate.hr_approved = False
        db.commit()
        db.refresh(candidate)
        logger.info(f"Candidate #{candidate.id} promoted to Shortlisted. Staged in PENDING_APPROVAL for recruiter review.")

    return candidate


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Delete candidate record and its stored CV file from disk (PII safeguard)."""
    candidate = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    # PII safeguard: delete stored CV file from disk
    if candidate.file_path:
        try:
            cv_path = Path(candidate.file_path)
            if cv_path.exists() and cv_path.is_file():
                cv_path.unlink()
                logger.info(f"Deleted CV file from disk for candidate #{candidate_id}: {cv_path}")
        except Exception as e:
            logger.warning(f"Could not delete CV file {candidate.file_path}: {e}")

    db.delete(candidate)
    db.commit()
    return None
