import time
import shutil
import uuid
import hashlib
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings, UPLOAD_DIR
from app.models.database import get_db, JobDescriptionDB, CandidateDB, UploadAttemptDB
from app.models.schemas import (
    JobDescriptionCreate,
    JobDescriptionResponse,
    BatchScreeningResponse,
    CandidateResponse,
    CandidateStatus,
    ExtractedProfile,
    CandidateEvaluation,
)
from app.services.parser_service import process_document, validate_file_content
from app.services.ai_screening_service import evaluate_candidate
from app.utils.logger import get_logger

logger = get_logger("screening_controller")
router = APIRouter(prefix="/api/screening", tags=["Screening & Jobs"])

MAX_BATCH_FILES = 50


@router.post("/jobs", response_model=JobDescriptionResponse, status_code=status.HTTP_201_CREATED)
def create_job(job_in: JobDescriptionCreate, db: Session = Depends(get_db)):
    """Create a new Job Description profile for screening."""
    job = JobDescriptionDB(
        title=job_in.title,
        department=job_in.department,
        required_skills=job_in.required_skills,
        mandatory_skills=job_in.mandatory_skills or [],
        experience_years=job_in.experience_years,
        education_requirements=job_in.education_requirements,
        description_text=job_in.description_text,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/jobs", response_model=List[JobDescriptionResponse])
def list_jobs(db: Session = Depends(get_db)):
    """List all registered Job Descriptions."""
    return db.query(JobDescriptionDB).order_by(JobDescriptionDB.created_at.desc()).all()


@router.get("/jobs/{job_id}", response_model=JobDescriptionResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Retrieve details for a specific Job Description."""
    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job Description not found")
    return job


@router.post("/batch", response_model=BatchScreeningResponse)
def upload_and_screen_batch(
    job_id: int = Form(...),
    auto_notify: bool = Form(False),  # Ignored: Batch screening NEVER dispatches emails automatically (Safeguard)
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """
    Synchronous threadpool endpoint processing multiple candidate CVs (PDF, JPG, PNG):
    1. Isolated per-file processing: one corrupted file never breaks the batch.
    2. File content-hash (SHA-256) duplicate protection per job.
    3. Parsing and OCR with mixed-page support and content validation.
    4. Deterministic AI hybrid scoring without regex.
    5. Safeguard: Batch endpoint NEVER sends emails. All shortlisted candidates are staged in 'PENDING_APPROVAL'.
    """
    start_time = time.time()
    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job Description with ID {job_id} not found.")

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_BATCH_FILES} files permitted per screening batch.")

    total_uploaded = len(files)
    candidates_created: List[CandidateDB] = []
    errors: List[dict] = []
    shortlisted_count = 0
    rejected_count = 0
    manual_review_count = 0
    failed_count = 0
    skipped_count = 0

    job_upload_dir = UPLOAD_DIR / f"job_{job_id}"
    job_upload_dir.mkdir(parents=True, exist_ok=True)

    for file in files:
        filename = file.filename or "unknown_cv"
        clean_name = Path(filename).name
        ext = Path(clean_name).suffix.lower()

        # Step A: Validate extension
        if ext not in [".pdf", ".jpg", ".jpeg", ".png"]:
            logger.warning(f"Skipping unsupported file type: {clean_name}")
            skipped_count += 1
            errors.append({"filename": clean_name, "error": f"Unsupported file extension '{ext}'."})
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                status="FAILED",
                error_message=f"Unsupported file extension '{ext}'.",
            )
            db.add(attempt)
            db.commit()
            continue

        # Step B: Read file bytes and compute content hash
        try:
            file_bytes = file.file.read()
        except Exception as read_err:
            failed_count += 1
            errors.append({"filename": clean_name, "error": f"Failed to read upload: {read_err}"})
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                status="FAILED",
                error_message=f"Read error: {read_err}",
            )
            db.add(attempt)
            db.commit()
            continue

        if not file_bytes or len(file_bytes) == 0:
            failed_count += 1
            errors.append({"filename": clean_name, "error": "Uploaded file is completely empty (0 bytes)."})
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                status="FAILED",
                error_message="Uploaded file is empty (0 bytes).",
            )
            db.add(attempt)
            db.commit()
            continue

        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # Step C: Check duplicate upload for this job
        existing_candidate = db.query(CandidateDB).filter(
            CandidateDB.job_id == job.id,
            CandidateDB.content_hash == file_hash,
        ).first()

        if existing_candidate:
            logger.info(f"Duplicate file skipped: {clean_name} matches candidate #{existing_candidate.id}")
            skipped_count += 1
            errors.append({
                "filename": clean_name,
                "error": f"Duplicate CV skipped: Exactly identical file already screened for this position (Candidate #{existing_candidate.id}: {existing_candidate.name})."
            })
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                content_hash=file_hash,
                status="SKIPPED_DUPLICATE",
                error_message=f"Duplicate of candidate #{existing_candidate.id}",
            )
            db.add(attempt)
            db.commit()
            continue

        # Step D: Save file to disk
        unique_stored_name = f"{uuid.uuid4().hex[:8]}_{clean_name}"
        saved_path = job_upload_dir / unique_stored_name

        try:
            with open(saved_path, "wb") as buffer:
                buffer.write(file_bytes)
        except Exception as e:
            logger.error(f"Error saving uploaded file {clean_name}: {e}")
            failed_count += 1
            errors.append({"filename": clean_name, "error": f"Failed to save uploaded file: {str(e)}"})
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                content_hash=file_hash,
                status="FAILED",
                error_message=str(e),
            )
            db.add(attempt)
            db.commit()
            continue

        # Step E: Parse and extract text
        try:
            doc_info = process_document(saved_path)
            raw_text = doc_info["raw_text"]
            file_type = doc_info["file_type"]
        except Exception as e:
            logger.error(f"Failed to process document {clean_name}: {e}")
            failed_count += 1
            errors.append({"filename": clean_name, "error": f"Parsing failed: {str(e)}"})
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                content_hash=file_hash,
                status="FAILED",
                error_message=str(e),
            )
            db.add(attempt)
            db.commit()
            if saved_path.exists():
                try:
                    saved_path.unlink()
                except Exception:
                    pass
            continue

        # Step F: Evaluate candidate profile
        is_unreadable = not raw_text.strip() or len(raw_text.strip()) < 20
        if is_unreadable:
            logger.warning(f"Empty or unreadable text extracted from {clean_name}. Marking for Manual Review.")
            raw_text = "Unreadable document text. OCR or parsing could not extract sufficient content."
            profile = ExtractedProfile(
                name=clean_name.replace(ext, "").replace("_", " ").title(),
                email="",
                phone="",
                education=[],
                skills=[],
                experience=[],
                projects=[],
                raw_text_snippet=raw_text,
            )
            evaluation = CandidateEvaluation(
                score=45.0,
                status=CandidateStatus.MANUAL_REVIEW,
                reasoning="Unreadable CV text. OCR or PDF parser could not extract legible content. Automatically routed to Manual Review for human recruiter inspection.",
                skills_match_score=0.0,
                experience_match_score=0.0,
                project_match_score=0.0,
                education_match_score=0.0,
                semantic_relevance_score=0.0,
            )
            ai_provider = "Document Parser (Unreadable Flag)"
            analysis_status = "UNREADABLE_DOCUMENT"
        else:
            try:
                profile, evaluation, ai_provider, analysis_status = evaluate_candidate(
                    raw_text=raw_text,
                    jd_title=job.title,
                    jd_text=job.description_text,
                    jd_required_skills=job.required_skills,
                    jd_min_experience=job.experience_years,
                    mandatory_skills=job.mandatory_skills,
                    jd_edu_requirement=job.education_requirements or "",
                )
            except Exception as e:
                logger.error(f"Screening evaluation failed for {clean_name}: {e}")
                failed_count += 1
                errors.append({"filename": clean_name, "error": f"Evaluation error: {str(e)}"})
                attempt = UploadAttemptDB(
                    job_id=job.id,
                    filename=clean_name,
                    content_hash=file_hash,
                    status="FAILED",
                    error_message=str(e),
                )
                db.add(attempt)
                db.commit()
                continue

        # Step G: Persist candidate to database
        try:
            candidate = CandidateDB(
                job_id=job.id,
                filename=clean_name,
                file_type=file_type,
                file_path=str(saved_path.resolve()),
                content_hash=file_hash,
                name=profile.name,
                email=profile.email,
                phone=profile.phone,
                raw_text=raw_text,
                score=evaluation.score,
                status=evaluation.status.value,
                reasoning=evaluation.reasoning,
                skills_score=evaluation.skills_match_score,
                experience_score=evaluation.experience_match_score,
                project_score=evaluation.project_match_score,
                education_score=evaluation.education_match_score,
                semantic_score=evaluation.semantic_relevance_score,
                ai_provider=ai_provider,
                analysis_status=analysis_status,
                # Human-in-the-loop: Always PENDING_APPROVAL for shortlisted; NEVER auto-dispatched
                email_status="PENDING_APPROVAL" if evaluation.status == CandidateStatus.SHORTLISTED else "SKIPPED",
                hr_approved=False,
                candidate_approved=False,
                hr_notified=False,
                candidate_notified=False,
            )
            candidate.education = profile.education
            candidate.skills = profile.skills
            candidate.experience = profile.experience
            candidate.projects = profile.projects
            candidate.matched_skills = evaluation.matched_skills
            candidate.missing_skills = evaluation.missing_skills

            db.add(candidate)

            attempt_status = "UNREADABLE" if analysis_status == "UNREADABLE_DOCUMENT" else "PROCESSED"
            attempt = UploadAttemptDB(
                job_id=job.id,
                filename=clean_name,
                content_hash=file_hash,
                status=attempt_status,
            )
            db.add(attempt)

            db.commit()
            db.refresh(candidate)

            if candidate.status == CandidateStatus.SHORTLISTED.value:
                shortlisted_count += 1
            elif candidate.status == CandidateStatus.REJECTED.value:
                rejected_count += 1
            else:
                manual_review_count += 1

            candidates_created.append(candidate)

        except Exception as db_err:
            db.rollback()
            logger.error(f"Failed to commit candidate record for {clean_name}: {db_err}")
            failed_count += 1
            errors.append({"filename": clean_name, "error": f"Database commit error: {str(db_err)}"})
            continue

    elapsed_time = round(time.time() - start_time, 2)
    logger.info(
        f"Batch screening completed in {elapsed_time}s. Processed: {len(candidates_created)}, "
        f"Shortlisted: {shortlisted_count}, Manual Review: {manual_review_count}, Rejected: {rejected_count}, "
        f"Failed: {failed_count}, Skipped: {skipped_count}"
    )

    return BatchScreeningResponse(
        job_id=job.id,
        total_uploaded=total_uploaded,
        total_processed=len(candidates_created),
        shortlisted_count=shortlisted_count,
        rejected_count=rejected_count,
        manual_review_count=manual_review_count,
        failed_count=failed_count,
        total_failed=failed_count,
        skipped_count=skipped_count,
        errors=errors,
        candidates=[CandidateResponse.model_validate(c) for c in candidates_created],
        processing_time_seconds=elapsed_time,
    )
