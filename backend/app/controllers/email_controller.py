from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.models.database import (
    get_db,
    CandidateDB,
    JobDescriptionDB,
    EmailLogDB,
    EmailTemplateDB,
    DEFAULT_EMAIL_TEMPLATES,
    seed_default_templates,
)
from app.models.schemas import (
    EmailNotificationRequest,
    EmailApprovalRequest,
    EmailLogResponse,
    CandidateResponse,
    CandidateStatus,
    EmailTemplateBase,
    EmailTemplateResponse,
    AIEmailGenerateRequest,
    AIEmailGenerateResponse,
    EmailPreviewRequest,
    EmailPreviewResponse,
    SendCustomEmailRequest,
    SendTestEmailRequest,
)
from app.services.email_service import (
    dispatch_candidate_notifications,
    generate_ai_email_content,
    render_placeholders,
    render_custom_email_html,
    send_custom_email,
)
from app.utils.logger import get_logger

logger = get_logger("email_controller")
router = APIRouter(prefix="/api/email", tags=["Email Automation"])


@router.get("/pending", response_model=List[CandidateResponse])
def get_pending_email_candidates(
    job_id: Optional[int] = Query(None, description="Filter by Job ID"),
    db: Session = Depends(get_db),
):
    """
    Get shortlisted candidates awaiting recruiter approval for email dispatch.
    Human-in-the-loop safeguard: Emails are not sent without recruiter review.
    """
    query = db.query(CandidateDB).filter(
        CandidateDB.status == CandidateStatus.SHORTLISTED.value,
        CandidateDB.email_status.in_(["PENDING_APPROVAL", "PARTIALLY_DISPATCHED"]),
    )
    if job_id:
        query = query.filter(CandidateDB.job_id == job_id)

    return query.order_by(CandidateDB.created_at.desc()).all()


@router.post("/approve")
@router.post("/approve/{candidate_id}")
def approve_candidate_notification(
    request: Optional[EmailApprovalRequest] = None,
    candidate_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """
    Explicit recruiter approval action to dispatch notification emails for a candidate.
    Dispatches:
    - Internal recruiter notification (if approve_hr=True)
    - Candidate interview confirmation (if approve_candidate=True)
    """
    target_id = candidate_id or (request.candidate_id if request else None)
    if not target_id:
        raise HTTPException(status_code=400, detail="Candidate ID is required.")

    cand = db.query(CandidateDB).filter(CandidateDB.id == target_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{target_id} not found.")

    if cand.status != CandidateStatus.SHORTLISTED.value:
        raise HTTPException(
            status_code=400,
            detail=f"Candidate #{cand.id} ({cand.name}) is in '{cand.status}' status. Only Shortlisted candidates can be approved for notification.",
        )

    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Associated Job Description not found.")

    res = dispatch_candidate_notifications(
        candidate=cand,
        job=job,
        db=db,
        notify_hr=request.approve_hr if request else True,
        notify_candidate=request.approve_candidate if request else True,
        force_resend=request.force_resend if request else False,
    )

    overall_status = "DUPLICATE_SKIPPED" if (
        res.get("hr_status") == "DUPLICATE_SKIPPED" and res.get("candidate_status") == "DUPLICATE_SKIPPED"
    ) else "APPROVED"

    return {
        "status": overall_status,
        "message": f"Dispatched approved notifications for {cand.name}.",
        "candidate_id": cand.id,
        "hr_status": res.get("hr_status"),
        "candidate_status": res.get("candidate_status"),
    }


@router.post("/notify")
def send_notifications(
    request: EmailNotificationRequest,
    db: Session = Depends(get_db),
):
    """
    Batch trigger recruiter-approved candidate emails for shortlisted profiles.
    - Operates with safe mock mode or real SMTP based on configuration.
    - Requires explicit recruiter action; never run automatically.
    """
    query = db.query(CandidateDB).filter(CandidateDB.status == CandidateStatus.SHORTLISTED.value)

    if request.job_id:
        query = query.filter(CandidateDB.job_id == request.job_id)
    if request.candidate_ids:
        query = query.filter(CandidateDB.id.in_(request.candidate_ids))

    shortlisted_candidates = query.all()
    if not shortlisted_candidates:
        return {
            "message": "No shortlisted candidates found matching the criteria.",
            "processed_count": 0,
            "results": [],
        }

    results = []
    for cand in shortlisted_candidates:
        job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()
        if not job:
            continue

        res = dispatch_candidate_notifications(
            candidate=cand,
            job=job,
            db=db,
            notify_hr=request.notify_hr,
            notify_candidate=request.notify_candidate,
            force_resend=request.force_resend,
        )
        results.append(res)

    return {
        "message": f"Processed notifications for {len(results)} candidate(s).",
        "processed_count": len(results),
        "results": results,
    }


@router.get("/logs", response_model=List[EmailLogResponse])
def get_email_logs(
    candidate_id: Optional[int] = Query(None, description="Filter by candidate ID"),
    limit: int = Query(200, le=2000),
    db: Session = Depends(get_db),
):
    """View audit trail of all automated email transmissions and mock dispatches."""
    query = db.query(EmailLogDB)
    if candidate_id:
        query = query.filter(EmailLogDB.candidate_id == candidate_id)

    return query.order_by(EmailLogDB.sent_at.desc()).limit(limit).all()


@router.get("/preview/{log_id}", response_class=HTMLResponse)
def preview_email_html(log_id: int, db: Session = Depends(get_db)):
    """Render the exact HTML email that was generated/sent."""
    log = db.query(EmailLogDB).filter(EmailLogDB.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Email log record not found")
    return HTMLResponse(content=log.body_html)


# -------------------------------------------------------------
# AI Email Generation & Template Management Endpoints
# -------------------------------------------------------------
@router.post("/generate-ai", response_model=AIEmailGenerateResponse)
def generate_ai_email(
    request: AIEmailGenerateRequest,
    db: Session = Depends(get_db),
):
    """
    Generate professional, personalized email content (subject and body)
    using Google Gemini based on factual candidate and job description data.
    """
    cand = db.query(CandidateDB).filter(CandidateDB.id == request.candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{request.candidate_id} not found.")

    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Associated Job Description not found.")

    result = generate_ai_email_content(
        candidate=cand,
        job=job,
        email_type=request.email_type,
        company_name=request.company_name or "TalentAI",
        hr_name=request.hr_name or "Recruitment Team",
        db=db,
    )

    return AIEmailGenerateResponse(
        subject=result["subject"],
        body=result["body"],
        email_type=result["email_type"],
        candidate_id=cand.id,
        ai_provider=result["ai_provider"],
        status=result["status"],
    )


@router.get("/templates", response_model=List[EmailTemplateResponse])
def get_email_templates(db: Session = Depends(get_db)):
    """Retrieve all available reusable email templates from the database."""
    templates = db.query(EmailTemplateDB).order_by(EmailTemplateDB.id.asc()).all()
    if not templates:
        seed_default_templates(db)
        templates = db.query(EmailTemplateDB).order_by(EmailTemplateDB.id.asc()).all()
    return templates


@router.get("/templates/{template_type}", response_model=EmailTemplateResponse)
def get_email_template_by_type(template_type: str, db: Session = Depends(get_db)):
    """Retrieve a specific email template by type (SHORTLISTED, REJECTED, MANUAL_REVIEW, HR_NOTIFICATION)."""
    t_type = template_type.upper()
    template = db.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == t_type).first()
    if not template:
        if t_type in DEFAULT_EMAIL_TEMPLATES:
            seed_default_templates(db)
            template = db.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == t_type).first()
    if not template:
        raise HTTPException(status_code=404, detail=f"Template for type '{template_type}' not found.")
    return template


@router.post("/templates", response_model=EmailTemplateResponse)
def save_or_update_template(
    template_data: EmailTemplateBase,
    db: Session = Depends(get_db),
):
    """Save or update a reusable email template in the database."""
    t_type = template_data.template_type.upper()
    existing = db.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == t_type).first()
    if existing:
        existing.name = template_data.name
        existing.subject = template_data.subject
        existing.body = template_data.body
        existing.is_default = False
        db.commit()
        db.refresh(existing)
        return existing
    else:
        new_tmpl = EmailTemplateDB(
            template_type=t_type,
            name=template_data.name,
            subject=template_data.subject,
            body=template_data.body,
            is_default=False,
        )
        db.add(new_tmpl)
        db.commit()
        db.refresh(new_tmpl)
        return new_tmpl


@router.post("/templates/{template_type}/reset", response_model=EmailTemplateResponse)
def reset_template(template_type: str, db: Session = Depends(get_db)):
    """Reset a specific email template back to the factory system default."""
    t_type = template_type.upper()
    if t_type not in DEFAULT_EMAIL_TEMPLATES:
        raise HTTPException(status_code=400, detail=f"No factory default exists for type '{template_type}'.")

    default_data = DEFAULT_EMAIL_TEMPLATES[t_type]
    template = db.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == t_type).first()
    if template:
        template.name = default_data["name"]
        template.subject = default_data["subject"]
        template.body = default_data["body"]
        template.is_default = True
    else:
        template = EmailTemplateDB(
            template_type=t_type,
            name=default_data["name"],
            subject=default_data["subject"],
            body=default_data["body"],
            is_default=True,
        )
        db.add(template)

    db.commit()
    db.refresh(template)
    return template


@router.post("/render-preview", response_model=EmailPreviewResponse)
def preview_rendered_email(
    request: EmailPreviewRequest,
    db: Session = Depends(get_db),
):
    """
    Renders placeholders in subject and body for a candidate, and returns
    full styled HTML preview along with any placeholder validation warnings.
    """
    cand = db.query(CandidateDB).filter(CandidateDB.id == request.candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{request.candidate_id} not found.")

    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Associated Job Description not found.")

    rend_sub, sub_warnings = render_placeholders(
        request.subject, cand, job, request.company_name or "TalentAI", request.hr_name or "Recruitment Team"
    )
    rend_body, body_warnings = render_placeholders(
        request.body, cand, job, request.company_name or "TalentAI", request.hr_name or "Recruitment Team"
    )

    rendered_html = render_custom_email_html(
        body_text=rend_body,
        subject=rend_sub,
        is_test=False,
        company_name=request.company_name or "TalentAI",
    )

    return EmailPreviewResponse(
        rendered_subject=rend_sub,
        rendered_body=rend_body,
        rendered_html=rendered_html,
        candidate_email=cand.email or "",
        candidate_name=cand.name or "Candidate",
        warnings=sub_warnings + body_warnings,
    )


@router.post("/send-custom")
def dispatch_custom_email(
    request: SendCustomEmailRequest,
    db: Session = Depends(get_db),
):
    """
    Dispatches a customized/edited email to candidate or HR team.
    Checks duplicate safeguards, validates email, logs to EmailLogDB, and updates candidate status.
    """
    cand = db.query(CandidateDB).filter(CandidateDB.id == request.candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{request.candidate_id} not found.")

    if not request.is_test and not request.force_resend:
        if cand.status and cand.status.lower() != "shortlisted" and (request.email_type.upper() in ["SHORTLISTED", "CANDIDATE_CONFIRMATION"]):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot send shortlisted invitation to a candidate in '{cand.status}' status without force_resend.",
            )

    job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Associated Job Description not found.")

    res = send_custom_email(
        candidate=cand,
        job=job,
        db=db,
        email_type=request.email_type,
        subject=request.subject,
        body=request.body,
        recipient_email=request.recipient_email,
        is_test=request.is_test,
        force_resend=request.force_resend,
        company_name=request.company_name or "TalentAI",
        hr_name=request.hr_name or "Recruitment Team",
    )

    if res.get("status") == "FAILED":
        raise HTTPException(status_code=400, detail=res.get("error", "Failed to dispatch email."))

    return res


@router.post("/send-test")
def dispatch_test_email(
    request: SendTestEmailRequest,
    db: Session = Depends(get_db),
):
    """
    Send a sandbox test email to an arbitrary recipient with clear [TEST EMAIL] identification.
    """
    cand = None
    job = None
    if request.candidate_id:
        cand = db.query(CandidateDB).filter(CandidateDB.id == request.candidate_id).first()
        if cand:
            job = db.query(JobDescriptionDB).filter(JobDescriptionDB.id == cand.job_id).first()

    # Fallback dummy candidate/job for standalone preview test
    if not cand:
        cand = CandidateDB(
            id=0,
            name="Sample Candidate",
            email=request.recipient_email,
            score=85.0,
            status="Shortlisted",
            reasoning="Sample demonstration candidate profile.",
        )
    if not job:
        job = JobDescriptionDB(
            id=0,
            title="Senior Engineer",
            department="Engineering",
        )

    res = send_custom_email(
        candidate=cand,
        job=job,
        db=db,
        email_type="TEST_EMAIL",
        subject=f"[TEST EMAIL] {request.subject}",
        body=request.body,
        recipient_email=request.recipient_email,
        is_test=True,
        force_resend=True,
        company_name=request.company_name or "TalentAI",
        hr_name=request.hr_name or "Recruitment Team",
    )

    return res

