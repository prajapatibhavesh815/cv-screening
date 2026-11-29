import os
import html as pyhtml
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from app.config import settings
from app.models.database import CandidateDB, EmailLogDB, JobDescriptionDB
from app.utils.logger import get_logger

logger = get_logger("email_service")


def render_hr_email_html(candidate: CandidateDB, job: JobDescriptionDB) -> str:
    """Render professional HTML email for the internal recruitment team with XSS protection and full profile metrics."""
    matched_skills = candidate.matched_skills or []
    skills_html = "".join(
        f"<span style='background:#e0f2fe;color:#0369a1;padding:4px 8px;border-radius:4px;margin-right:5px;font-size:12px;'>{pyhtml.escape(s)}</span>"
        for s in matched_skills[:8]
    )
    if not skills_html:
        skills_html = "<span>None explicitly listed</span>"

    safe_name = pyhtml.escape(candidate.name or "Unknown Candidate")
    safe_email = pyhtml.escape(candidate.email or "N/A")
    safe_phone = pyhtml.escape(candidate.phone or "N/A")
    safe_title = pyhtml.escape(job.title or "Position")
    safe_reasoning = pyhtml.escape(candidate.reasoning or "Profile meets shortlisting criteria.")
    safe_filename = pyhtml.escape(candidate.filename or "cv_file")
    safe_file_type = pyhtml.escape(candidate.file_type or "PDF")

    exp_entries = []
    if candidate.experience:
        for e in candidate.experience[:3]:
            if isinstance(e, dict):
                r = e.get("role_or_detail") or f"{e.get('role', '')} at {e.get('company', '')} ({e.get('duration', '')})".strip()
                if r:
                    exp_entries.append(pyhtml.escape(r))
            elif isinstance(e, str):
                exp_entries.append(pyhtml.escape(e))
    exp_display = "; ".join(exp_entries) if exp_entries else f"{(candidate.experience_score or 0.0):.0f}% relevant experience alignment"

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Candidate Shortlisted: {safe_name}</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
    <div style="max-width: 650px; margin: 0 auto; background: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);">
        <div style="background: #0284c7; padding: 20px 24px; color: #ffffff;">
            <h2 style="margin: 0; font-size: 20px;">🎯 Candidate Shortlisted Notification</h2>
            <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Position: <strong>{safe_title}</strong></p>
        </div>

        <div style="padding: 24px;">
            <p style="font-size: 15px; line-height: 1.5;">Hello Recruitment Team,</p>
            <p style="font-size: 14px; color: #475569;">A new candidate has met the automated screening criteria and has been approved for the interview stage.</p>

            <table style="width: 100%; border-collapse: collapse; margin: 20px 0; font-size: 14px;">
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; width: 35%; color: #64748b;">Candidate Name:</td>
                    <td style="padding: 10px 0; color: #0f172a; font-weight: 600;">{safe_name}</td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Email Address:</td>
                    <td style="padding: 10px 0; color: #0f172a;"><a href="mailto:{safe_email}" style="color:#0284c7;">{safe_email}</a></td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Contact Number:</td>
                    <td style="padding: 10px 0; color: #0f172a;">{safe_phone}</td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Overall Match Score:</td>
                    <td style="padding: 10px 0;">
                        <span style="background: #dcfce7; color: #15803d; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 14px;">
                            {candidate.score}% MATCH
                        </span>
                    </td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Key Matched Skills:</td>
                    <td style="padding: 10px 0;">{skills_html}</td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Experience Profile:</td>
                    <td style="padding: 10px 0; color: #334155;">{exp_display}</td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">Score Breakdown:</td>
                    <td style="padding: 10px 0; font-size: 12px; color: #475569;">
                        Skills: {candidate.skills_score}% · Experience: {candidate.experience_score}% · Projects: {candidate.project_score}% · Semantic: {candidate.semantic_score}%
                    </td>
                </tr>
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 10px 0; font-weight: bold; color: #64748b;">CV Reference:</td>
                    <td style="padding: 10px 0; color: #475569;"><code>{safe_filename}</code> ({safe_file_type})</td>
                </tr>
            </table>

            <div style="background: #f8fafc; border-left: 4px solid #0284c7; padding: 14px 16px; margin: 18px 0; border-radius: 0 4px 4px 0;">
                <h4 style="margin: 0 0 6px 0; color: #0369a1; font-size: 14px;">Shortlisting Rationale</h4>
                <p style="margin: 0; font-size: 13px; color: #334155; line-height: 1.5;">{safe_reasoning}</p>
            </div>

            <p style="font-size: 13px; color: #64748b; margin-top: 24px;">Please review the profile in the recruitment portal to schedule the interview.</p>
        </div>

        <div style="background: #f1f5f9; padding: 12px 24px; font-size: 12px; color: #94a3b8; text-align: center;">
            AI Recruitment Automation Engine • Confidential Internal Communication
        </div>
    </div>
</body>
</html>"""


def render_candidate_email_html(candidate: CandidateDB, job: JobDescriptionDB) -> str:
    """Render professional HTML confirmation email for the shortlisted candidate with XSS protection."""
    first_name = pyhtml.escape(candidate.name.split()[0] if candidate.name else "Candidate")
    safe_name = pyhtml.escape(candidate.name or "Candidate")
    safe_title = pyhtml.escape(job.title or "Position")

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Application Update: {safe_title}</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
    <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);">
        <div style="background: #0f766e; padding: 22px 24px; color: #ffffff;">
            <h2 style="margin: 0; font-size: 22px;">🎉 Congratulations, {first_name}!</h2>
            <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Update regarding your application for <strong>{safe_title}</strong></p>
        </div>

        <div style="padding: 24px; line-height: 1.6; font-size: 14px; color: #334155;">
            <p>Dear {safe_name},</p>
            <p>Thank you for expressing interest in joining our team! We have carefully reviewed your application, skills, and background for the <strong>{safe_title}</strong> position.</p>

            <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 6px; padding: 16px; margin: 20px 0;">
                <p style="margin: 0; color: #166534; font-weight: 600; font-size: 15px;">
                    ✅ Your profile has been shortlisted for the next stage of our recruitment process!
                </p>
            </div>

            <h4 style="color: #0f172a; margin: 20px 0 10px 0; font-size: 15px;">Next Steps in the Hiring Process:</h4>
            <ol style="padding-left: 20px; margin: 0 0 20px 0; color: #475569;">
                <li style="margin-bottom: 8px;"><strong>Introductory Call:</strong> A member of our talent team will contact you within 2 business days to discuss role expectations and answer any questions.</li>
                <li style="margin-bottom: 8px;"><strong>Technical Discussion:</strong> A 45-minute virtual conversation with one of our engineering leads.</li>
                <li><strong>Practical Alignment:</strong> Final discussion regarding team fit and project alignment.</li>
            </ol>

            <p>If you have any questions or updated availability in the meantime, please feel free to reply directly to this email.</p>

            <p style="margin-top: 24px;">
                Warm regards,<br>
                <strong>{pyhtml.escape(settings.SMTP_FROM_NAME)}</strong><br>
                <span style="color: #64748b; font-size: 13px;">Talent & People Operations</span>
            </p>
        </div>

        <div style="background: #f1f5f9; padding: 12px 24px; font-size: 12px; color: #94a3b8; text-align: center;">
            This is an automated notification sent via the AI Recruitment System.
        </div>
    </div>
</body>
</html>"""


def send_smtp_email(
    to_email: str,
    subject: str,
    body_html: str,
    attachment_path: Optional[str] = None,
) -> bool:
    """Send real email via SMTP credentials with header injection protection and RFC 2231 attachment encoding."""
    try:
        # Reject header injection: strip CR and LF characters
        clean_to = to_email.replace("\r", "").replace("\n", "").strip()
        clean_subject = subject.replace("\r", "").replace("\n", "").strip()
        clean_from_name = settings.SMTP_FROM_NAME.replace("\r", "").replace("\n", "").strip()
        clean_from_email = settings.SMTP_FROM_EMAIL.replace("\r", "").replace("\n", "").strip()

        msg = MIMEMultipart("mixed")
        msg["From"] = f"{clean_from_name} <{clean_from_email}>"
        msg["To"] = clean_to
        msg["Subject"] = clean_subject

        msg.attach(MIMEText(body_html, "html"))

        # Optional attachment (CV file) with RFC 2231 compliance
        if attachment_path and Path(attachment_path).exists():
            file_path = Path(attachment_path)
            part = MIMEBase("application", "octet-stream")
            with open(file_path, "rb") as attachment:
                part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", "attachment", filename=file_path.name)
            msg.attach(part)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10.0) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(clean_from_email, clean_to, msg.as_string())

        logger.info(f"Real SMTP email successfully dispatched to {clean_to}")
        return True
    except Exception as e:
        logger.error(f"Failed to dispatch SMTP email to {to_email}: {e}")
        return False


def dispatch_candidate_notifications(
    candidate: CandidateDB,
    job: JobDescriptionDB,
    db: Session,
    notify_hr: bool = True,
    notify_candidate: bool = True,
    force_resend: bool = False,
) -> Dict[str, Any]:
    """
    Controlled email dispatch with multi-layer safeguards:
    1. Validates candidate is Shortlisted.
    2. Validates deduplication in database.
    3. Handles mock vs real SMTP transmission.
    4. Updates candidate notification audit flags.
    """
    results = {
        "candidate_id": candidate.id,
        "candidate_name": candidate.name,
        "hr_status": "SKIPPED",
        "candidate_status": "SKIPPED",
    }

    if candidate.status != "Shortlisted":
        logger.info(f"Candidate {candidate.id} ({candidate.name}) is not shortlisted. Skipping automated emails.")
        results["message"] = "Candidate is not shortlisted."
        return results

    # -------------------------------------------------------------
    # A. Internal HR Notification
    # -------------------------------------------------------------
    if notify_hr:
        hr_existing = db.query(EmailLogDB).filter(
            EmailLogDB.candidate_id == candidate.id,
            EmailLogDB.email_type == "HR_NOTIFICATION",
            EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
        ).first()

        if hr_existing and not force_resend:
            logger.info(f"Duplicate safeguard: HR notification already sent for candidate {candidate.id}. Skipping.")
            results["hr_status"] = "DUPLICATE_SKIPPED"
        else:
            # Generate personalized AI content (falls back to saved template if Gemini unavailable)
            hr_ai = generate_ai_email_content(
                candidate=candidate,
                job=job,
                email_type="HR_NOTIFICATION",
                company_name=settings.SMTP_FROM_NAME,
                hr_name=settings.SMTP_FROM_NAME,
                db=db,
            )
            hr_subject = hr_ai.get("subject") or f"🎯 Candidate Shortlisted: {candidate.name} ({candidate.score}% Match) - {job.title}"
            hr_body = hr_ai.get("body", "")
            hr_html = render_custom_email_html(hr_body, hr_subject, is_test=False, company_name=settings.SMTP_FROM_NAME) if hr_body else render_hr_email_html(candidate, job)

            if settings.EMAIL_MOCK_MODE:
                status = "MOCK_SENT"
                logger.info(f"[MOCK MODE] HR notification simulated for candidate {candidate.name} to {settings.HR_NOTIFICATION_EMAIL}")
            else:
                sent = send_smtp_email(settings.HR_NOTIFICATION_EMAIL, hr_subject, hr_html, candidate.file_path)
                status = "SENT" if sent else "FAILED"

            email_log = EmailLogDB(
                candidate_id=candidate.id,
                job_id=job.id,
                candidate_name=candidate.name,
                recipient_email=settings.HR_NOTIFICATION_EMAIL,
                email_type="HR_NOTIFICATION",
                subject=hr_subject,
                body_html=hr_html,
                body_preview=hr_body[:180].replace("\n", " ").strip() if hr_body else f"Shortlisted for {job.title} with {candidate.score}% match score.",
                status=status,
            )
            db.add(email_log)
            candidate.hr_notified = (status in ["SENT", "MOCK_SENT"])
            candidate.hr_approved = True
            results["hr_status"] = status

    # -------------------------------------------------------------
    # B. Candidate Notification
    # -------------------------------------------------------------
    if notify_candidate:
        target_email = candidate.email.strip() if candidate.email else ""
        if not target_email or "@" not in target_email:
            results["candidate_status"] = "INVALID_EMAIL"
            logger.warning(f"Candidate {candidate.id} has invalid or missing email: '{target_email}'.")
        else:
            cand_existing = db.query(EmailLogDB).filter(
                EmailLogDB.candidate_id == candidate.id,
                EmailLogDB.email_type == "CANDIDATE_CONFIRMATION",
                EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
            ).first()

            if cand_existing and not force_resend:
                logger.info(f"Duplicate safeguard: Candidate notification already sent to {target_email}. Skipping.")
                results["candidate_status"] = "DUPLICATE_SKIPPED"
            else:
                # Generate personalized AI content (falls back to saved template if Gemini unavailable)
                cand_ai = generate_ai_email_content(
                    candidate=candidate,
                    job=job,
                    email_type="SHORTLISTED",
                    company_name=settings.SMTP_FROM_NAME,
                    hr_name=settings.SMTP_FROM_NAME,
                    db=db,
                )
                cand_subject = cand_ai.get("subject") or f"Application Update: Shortlisted for {job.title} at {settings.SMTP_FROM_NAME}"
                cand_body = cand_ai.get("body", "")
                cand_html = render_custom_email_html(cand_body, cand_subject, is_test=False, company_name=settings.SMTP_FROM_NAME) if cand_body else render_candidate_email_html(candidate, job)

                if settings.EMAIL_MOCK_MODE:
                    status = "MOCK_SENT"
                    logger.info(f"[MOCK MODE] Candidate confirmation simulated for {candidate.name} to {target_email}")
                else:
                    sent = send_smtp_email(target_email, cand_subject, cand_html)
                    status = "SENT" if sent else "FAILED"

                email_log = EmailLogDB(
                    candidate_id=candidate.id,
                    job_id=job.id,
                    candidate_name=candidate.name,
                    recipient_email=target_email,
                    email_type="CANDIDATE_CONFIRMATION",
                    subject=cand_subject,
                    body_html=cand_html,
                    body_preview=cand_body[:180].replace("\n", " ").strip() if cand_body else f"Shortlisting confirmation for position: {job.title}.",
                    status=status,
                )
                db.add(email_log)
                candidate.candidate_notified = (status in ["SENT", "MOCK_SENT"])
                candidate.candidate_approved = True
                results["candidate_status"] = status

    if candidate.hr_notified and candidate.candidate_notified:
        candidate.email_status = "DISPATCHED"
    elif candidate.hr_notified or candidate.candidate_notified:
        candidate.email_status = "PARTIALLY_DISPATCHED"

    db.commit()
    db.refresh(candidate)
    return results


# -------------------------------------------------------------
# AI Email Generation & Template Customization Helpers
# -------------------------------------------------------------
def render_placeholders(
    template_str: str,
    candidate: CandidateDB,
    job: JobDescriptionDB,
    company_name: str = "Seawind Solution",
    hr_name: str = "HR Team",
) -> Tuple[str, List[str]]:
    """
    Replace dynamic placeholders in template_str with actual candidate and job attributes:
    {{candidate_name}}
    {{job_title}}
    {{matching_score}}
    {{technical_skills}}
    {{experience}}
    {{screening_reason}}
    {{company_name}}
    {{hr_name}}
    Returns: (rendered_string, warnings_list)
    """
    skills = candidate.matched_skills or candidate.skills or []
    skills_str = ", ".join(skills) if skills else "Relevant Technical Skills"

    exp_val = candidate.experience_score if getattr(candidate, "experience_score", None) is not None else 0.0
    exp_str = f"{exp_val:.0f}% relevant experience alignment"
    if candidate.experience:
        exp_entries = []
        for e in candidate.experience[:3]:
            if isinstance(e, dict):
                r = e.get("role_or_detail") or f"{e.get('role', '')} at {e.get('company', '')}".strip()
                if r:
                    exp_entries.append(r)
            elif isinstance(e, str):
                exp_entries.append(e)
        if exp_entries:
            exp_str = "; ".join(exp_entries)

    score_val = candidate.score if getattr(candidate, "score", None) is not None else 0.0
    replacements = {
        "{{candidate_name}}": candidate.name or "Candidate",
        "{{job_title}}": job.title or "Open Role",
        "{{matching_score}}": f"{score_val:.1f}",
        "{{technical_skills}}": skills_str,
        "{{experience}}": exp_str,
        "{{screening_reason}}": candidate.reasoning or "Profile aligned with role requirements.",
        "{{company_name}}": company_name or settings.SMTP_FROM_NAME or "TalentAI",
        "{{hr_name}}": hr_name or settings.SMTP_FROM_NAME or "Recruitment Team",
    }

    rendered = template_str or ""
    for ph, val in replacements.items():
        rendered = rendered.replace(ph, str(val))

    # Detect any remaining unrendered placeholders
    unresolved = []
    pos = 0
    while True:
        start = rendered.find("{{", pos)
        if start == -1:
            break
        end = rendered.find("}}", start + 2)
        if end == -1:
            break
        token = rendered[start : end + 2]
        if token not in unresolved:
            unresolved.append(token)
        pos = end + 2
    warnings = [f"Unresolved placeholder: {r}" for r in unresolved]

    return rendered, warnings


def render_custom_email_html(
    body_text: str,
    subject: str,
    is_test: bool = False,
    company_name: str = "Seawind Solution",
) -> str:
    """Format plain text / markdown body into a clean responsive email HTML layout."""
    import html as pyhtml

    paragraphs = (body_text or "").strip().split("\n\n")
    formatted_body = ""
    for p in paragraphs:
        lines = [pyhtml.escape(l.strip()) for l in p.split("\n") if l.strip()]
        if lines:
            formatted_body += f"<p style='margin:0 0 14px 0;line-height:1.6;'>{'<br>'.join(lines)}</p>"

    test_banner = ""
    if is_test:
        test_banner = """
        <div style="background:#fef3c7;border-bottom:2px solid #f59e0b;padding:12px 20px;color:#92400e;font-size:12px;font-weight:700;text-align:center;">
            🧪 [SANDBOX TEST EMAIL] — This is a test transmission for recruitment verification.
        </div>
        """

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{pyhtml.escape(subject)}</title>
</head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;background-color:#f8fafc;margin:0;padding:24px;color:#1e293b;">
    <div style="max-width:620px;margin:0 auto;background:#ffffff;border-radius:10px;border:1px solid #e2e8f0;overflow:hidden;box-shadow:0 4px 6px -1px rgba(0,0,0,0.05);">
        {test_banner}
        <div style="background:#4f46e5;padding:20px 24px;color:#ffffff;">
            <h2 style="margin:0;font-size:18px;font-weight:700;">{pyhtml.escape(subject)}</h2>
            <p style="margin:4px 0 0 0;opacity:0.85;font-size:13px;">{pyhtml.escape(company_name)} Recruitment Operations</p>
        </div>
        <div style="padding:24px;font-size:14px;color:#334155;">
            {formatted_body}
        </div>
        <div style="background:#f1f5f9;padding:12px 24px;font-size:11.5px;color:#94a3b8;text-align:center;border-top:1px solid #e2e8f0;">
            Sent securely via {pyhtml.escape(company_name)} AI Recruitment Platform
        </div>
    </div>
</body>
</html>"""


def generate_ai_email_content(
    candidate: CandidateDB,
    job: JobDescriptionDB,
    email_type: str = "SHORTLISTED",
    company_name: str = "Seawind Solution",
    hr_name: str = "HR Team",
    db: Optional[Session] = None,
) -> Dict[str, str]:
    """
    Generate personalized email subject and body using Google Gemini.
    Falls back gracefully to default template with placeholders if Gemini is unavailable or errors out.
    """
    import json
    from app.models.database import EmailTemplateDB, DEFAULT_EMAIL_TEMPLATES

    email_type_upper = (email_type or "SHORTLISTED").upper()

    # Fallback template retriever
    def _get_fallback():
        tmpl_sub = ""
        tmpl_body = ""
        if db:
            db_tmpl = db.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == email_type_upper).first()
            if db_tmpl:
                tmpl_sub, tmpl_body = db_tmpl.subject, db_tmpl.body

        if not tmpl_sub and email_type_upper in DEFAULT_EMAIL_TEMPLATES:
            tmpl_sub = DEFAULT_EMAIL_TEMPLATES[email_type_upper]["subject"]
            tmpl_body = DEFAULT_EMAIL_TEMPLATES[email_type_upper]["body"]

        if not tmpl_sub:
            tmpl_sub = f"Application Update for {job.title} at {company_name}"
            tmpl_body = f"Dear {candidate.name},\n\nThank you for applying for the {job.title} position at {company_name}.\n\nBest regards,\n{hr_name}"

        rend_sub, _ = render_placeholders(tmpl_sub, candidate, job, company_name, hr_name)
        rend_body, _ = render_placeholders(tmpl_body, candidate, job, company_name, hr_name)
        return rend_sub, rend_body

    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        logger.info("GEMINI_API_KEY not configured. Using default template fallback for email generation.")
        sub, body = _get_fallback()
        return {
            "subject": sub,
            "body": body,
            "email_type": email_type_upper,
            "candidate_id": candidate.id,
            "ai_provider": "Default Template (No API Key)",
            "status": "FALLBACK_NO_API_KEY",
        }

    try:
        from google import genai
        from google.genai import types

        model_name = settings.GEMINI_MODEL or "gemini-3.5-flash-lite"
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30000))

        role_prompts = {
            "SHORTLISTED": (
                "CATEGORY: Candidate Shortlisting Invitation\n"
                f"SUBJECT EXACT FORMAT: Application Shortlisted – {job.title} | {company_name or 'Seawind Solution'}\n"
                "TONE: Highly professional, polite, warm, and congratulatory.\n"
                "CONTENT STRUCTURE & TEMPLATE (Follow this exact layout closely):\n"
                f"Dear {candidate.name},\n\n"
                f"Thank you for applying for the {job.title} position at {company_name or 'Seawind Solution'}.\n\n"
                "We are pleased to inform you that your profile has been shortlisted for the next stage of our recruitment process.\n\n"
                "Our HR team will contact you shortly regarding the next steps.\n\n"
                "Congratulations!\n\n"
                "Best Regards,\n"
                f"{hr_name or 'HR Team'}\n"
                f"{company_name or 'Seawind Solution'}"
            ),
            "REJECTED": (
                "CATEGORY: Candidate Rejection Notice\n"
                "TONE: Empathetic, respectful, constructive, and dignified. Never blunt, robotic, or harsh.\n"
                "CONTENT REQUIREMENTS:\n"
                "1. Address the candidate respectfully by name.\n"
                "2. Thank them sincerely for their time, effort, and interest in joining the company.\n"
                "3. Positively acknowledge their experience and qualifications.\n"
                "4. Tactfully explain that due to an exceptionally competitive applicant pool, we have chosen to move forward with candidates "
                "whose specific experience more directly aligns with the immediate technical priorities of this particular role.\n"
                "5. Encourage them by noting that their profile will be kept active in our talent network for suitable future opportunities.\n"
                "6. Close with a sincere and professional wish for their continued success in their career journey."
            ),
            "MANUAL_REVIEW": (
                "CATEGORY: Internal HR / Recruiter Action Required Alert\n"
                "TONE: Objective, analytical, structured recruiter memorandum.\n"
                "CONTENT REQUIREMENTS:\n"
                "1. Clear subject indicating action required for the candidate and position.\n"
                "2. Executive Candidate Summary: Name, Position Applied, Match Score, Verified Skills, Missing Skills, and Experience Summary.\n"
                "3. Rationale for Manual Review: Explain clearly why human evaluation is required (e.g. score in the 50-74% review band, "
                "borderline experience years, or unproven mandatory competencies needing recruiter verification).\n"
                "4. Specific Recruiter Action Items: A concise numbered checklist (1. Review attached CV details, 2. Validate unverified competencies "
                "via phone screen, 3. Record official hiring determination in the recruitment portal).\n"
                "5. Sign-off from the Talent Operations System."
            ),
            "HR_NOTIFICATION": (
                "CATEGORY: Internal HR Screening Summary & Shortlist Alert\n"
                "TONE: Concise, high-impact executive briefing for hiring managers and recruiters.\n"
                "CONTENT REQUIREMENTS:\n"
                "1. Subject line highlighting candidate name, match score, and job position.\n"
                "2. Candidate Profile Snapshot: Name, Email, Phone, Match Score, Top Verified Skills, and Experience alignment.\n"
                "3. Evaluation Summary: Brief overview of core strengths and why the candidate successfully passed screening thresholds.\n"
                "4. Action Item: Notice to initiate interview coordination and scheduling with the candidate.\n"
                "5. Sign-off from ATS Automated Dispatch."
            ),
        }
        type_prompt_instructions = role_prompts.get(email_type_upper, role_prompts["SHORTLISTED"])

        system_instruction = (
            "You are an expert HR and recruitment communication copywriter working for a modern, top-tier enterprise ATS.\n"
            "Your objective is to produce tailored, highly personalized, and empathetic business emails based strictly on candidate records.\n"
            "STRICT INTEGRITY RULES:\n"
            "1. Base all facts, skills, and qualifications strictly on the provided candidate and job details.\n"
            "2. Never hallucinate fake interview dates, false promises, compensation numbers, or unverified claims.\n"
            "3. Do not use generic, robotic cliches; write in a polished, engaging, human recruitment tone.\n"
            "4. Return ONLY a valid JSON object matching the requested schema with 'subject' and 'body' keys."
        )

        prompt = f"""
{type_prompt_instructions}

CONTEXT & PARTIES:
- Company Name: {company_name or 'TalentAI'}
- Recruiter / HR Sender: {hr_name or 'Recruitment Team'}

CANDIDATE FACTUAL RECORD:
- Full Name: {candidate.name}
- Candidate Email: {candidate.email or 'N/A'}
- Position Applied: {job.title}
- Department: {job.department or 'Engineering / General'}
- Match Score: {candidate.score:.1f}%
- Screening Decision: {candidate.status}
- Verified Matched Skills: {', '.join(candidate.matched_skills or candidate.skills or []) or 'Demonstrated technical competencies'}
- Missing / Unproven Skills: {', '.join(candidate.missing_skills or []) or 'None'}
- Candidate Experience Record: {candidate.reasoning or 'Qualified background matching role specifications'}

Produce a personalized, complete, ready-to-send email body and subject line.
JSON SCHEMA:
{{
  "subject": "Compelling, professional subject line",
  "body": "Complete multi-paragraph email body with clean formatting and appropriate greeting and sign-off"
}}
"""

        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )

        content = response.text.strip()
        data = json.loads(content)

        return {
            "subject": data.get("subject") or f"Update on your application: {job.title}",
            "body": data.get("body") or f"Dear {candidate.name},\n\nThank you for applying.",
            "email_type": email_type_upper,
            "candidate_id": candidate.id,
            "ai_provider": f"Google Gemini ({model_name})",
            "status": "SUCCESS",
        }

    except Exception as e:
        logger.warning(f"Gemini email generation failed ({e}). Falling back to default template.")
        sub, body = _get_fallback()
        return {
            "subject": sub,
            "body": body,
            "email_type": email_type_upper,
            "candidate_id": candidate.id,
            "ai_provider": f"Default Template Fallback ({type(e).__name__})",
            "status": "FALLBACK_ERROR",
        }


def send_custom_email(
    candidate: CandidateDB,
    job: JobDescriptionDB,
    db: Session,
    email_type: str,
    subject: str,
    body: str,
    recipient_email: Optional[str] = None,
    is_test: bool = False,
    force_resend: bool = False,
    company_name: str = "TalentAI",
    hr_name: str = "Recruitment Team",
) -> Dict[str, Any]:
    """
    Send an edited/customized email with full safeguards, placeholder validation, and audit logging.
    """
    rend_sub, sub_warnings = render_placeholders(subject, candidate, job, company_name, hr_name)
    rend_body, body_warnings = render_placeholders(body, candidate, job, company_name, hr_name)
    warnings = sub_warnings + body_warnings

    # Explicit allow-lists for recipient routing (not naive string search)
    HR_EMAIL_TYPES = {"HR_NOTIFICATION", "MANUAL_REVIEW", "HR_SCREENING_ALERT", "HR_SCREENING_DIGEST"}
    CANDIDATE_EMAIL_TYPES = {"CANDIDATE_CONFIRMATION", "SHORTLISTED", "REJECTED", "REJECTION_NOTICE", "CANDIDATE_SHORTLIST"}

    is_hr_email = email_type.upper() in HR_EMAIL_TYPES
    if is_hr_email:
        target_email = (recipient_email or settings.HR_NOTIFICATION_EMAIL or "").strip()
    else:
        target_email = (recipient_email or candidate.email or "").strip()

    if not target_email or "@" not in target_email:
        return {
            "status": "FAILED",
            "error": f"Invalid recipient email address: '{target_email}'.",
            "warnings": warnings,
        }

    # Status check: Block shortlist-type emails to non-Shortlisted candidates unless force_resend
    SHORTLIST_EMAIL_TYPES = {"SHORTLISTED", "CANDIDATE_CONFIRMATION", "CANDIDATE_SHORTLIST"}
    if not is_test and candidate.status != "Shortlisted" and email_type.upper() in SHORTLIST_EMAIL_TYPES and not force_resend:
        return {
            "status": "FAILED",
            "error": f"Candidate is in '{candidate.status}' status. Sending a Shortlisted invitation requires explicit confirmation (force_resend).",
            "warnings": warnings,
        }

    # Duplicate check for non-test emails
    if not is_test and not force_resend:
        if is_hr_email:
            # HR duplicate check scoped to (candidate_id + job_id) so HR gets alerts per job, not globally blocked
            existing = db.query(EmailLogDB).filter(
                EmailLogDB.candidate_id == candidate.id,
                EmailLogDB.job_id == job.id,
                EmailLogDB.email_type == email_type,
                EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
            ).first()
        else:
            # Candidate duplicate check scoped to candidate_id OR (recipient_email AND job_id)
            existing = db.query(EmailLogDB).filter(
                (EmailLogDB.candidate_id == candidate.id) | (
                    (EmailLogDB.recipient_email == target_email) & (EmailLogDB.job_id == job.id)
                ),
                EmailLogDB.email_type == email_type,
                EmailLogDB.status.in_(["SENT", "MOCK_SENT"]),
            ).first()

        if existing:
            logger.info(f"Duplicate prevented: {email_type} already sent to {target_email} for candidate #{candidate.id}.")
            return {
                "status": "DUPLICATE_SKIPPED",
                "message": f"Duplicate prevented: Email of type '{email_type}' was already sent to this candidate.",
                "warnings": warnings,
            }

    # Render HTML
    email_html = render_custom_email_html(
        body_text=rend_body,
        subject=rend_sub,
        is_test=is_test,
        company_name=company_name,
    )

    # Dispatch logic: if MOCK mode is off, deliver via real SMTP even for test emails
    if settings.EMAIL_MOCK_MODE:
        status = "MOCK_SENT"
        logger.info(f"[MOCK MODE] {'Test ' if is_test else ''}Custom email ({email_type}) simulated to {target_email}")
    else:
        sent = send_smtp_email(target_email, rend_sub, email_html, candidate.file_path if not is_test else None)
        status = "SENT" if sent else "FAILED"

    # Save audit log
    log = EmailLogDB(
        candidate_id=candidate.id,
        job_id=job.id,
        candidate_name=candidate.name,
        recipient_email=target_email,
        email_type=f"{email_type}_TEST" if is_test else email_type,
        subject=rend_sub,
        body_html=email_html,
        body_preview=rend_body[:200].replace("\n", " "),
        status=status,
    )
    db.add(log)

    # Update candidate notification state if it was a real non-test dispatch
    if not is_test and status in ["SENT", "MOCK_SENT"]:
        if "HR" in email_type:
            candidate.hr_notified = True
            candidate.hr_approved = True
        else:
            candidate.candidate_notified = True
            candidate.candidate_approved = True

        if candidate.candidate_notified and candidate.hr_notified:
            candidate.email_status = "DISPATCHED"
        elif candidate.candidate_notified or candidate.hr_notified:
            candidate.email_status = "PARTIALLY_DISPATCHED"

    db.commit()
    db.refresh(log)

    return {
        "status": status,
        "log_id": log.id,
        "recipient_email": target_email,
        "subject": rend_sub,
        "warnings": warnings,
        "message": f"Email successfully dispatched ({status}) to {target_email}.",
    }

