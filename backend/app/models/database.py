import json
from datetime import datetime, timezone
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("database")

Base = declarative_base()
_resolved_url = settings.get_resolved_db_url()
engine = create_engine(
    _resolved_url,
    connect_args={"check_same_thread": False} if "sqlite" in _resolved_url else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def utc_now():
    return datetime.now(timezone.utc)


class JobDescriptionDB(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    department = Column(String(100), default="Engineering")
    required_skills_json = Column(Text, default="[]")
    mandatory_skills_json = Column(Text, default="[]")
    experience_years = Column(Float, default=0.0)
    education_requirements = Column(String(255), default="")
    description_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)

    candidates = relationship("CandidateDB", back_populates="job_description", cascade="all, delete-orphan")

    @property
    def required_skills(self):
        try:
            return json.loads(self.required_skills_json) if self.required_skills_json else []
        except Exception:
            return []

    @required_skills.setter
    def required_skills(self, value):
        self.required_skills_json = json.dumps(value or [])

    @property
    def mandatory_skills(self):
        try:
            return json.loads(self.mandatory_skills_json) if self.mandatory_skills_json else []
        except Exception:
            return []

    @mandatory_skills.setter
    def mandatory_skills(self, value):
        self.mandatory_skills_json = json.dumps(value or [])


class CandidateDB(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False, default="unnamed_cv.pdf")
    file_type = Column(String(50), nullable=False, default="application/pdf")
    file_path = Column(String(500), nullable=False, default="")
    content_hash = Column(String(64), nullable=True, index=True)

    # Extracted fields
    name = Column(String(255), default="Unknown Candidate")
    email = Column(String(255), default="")
    phone = Column(String(100), default="")
    education_json = Column(Text, default="[]")
    skills_json = Column(Text, default="[]")
    experience_json = Column(Text, default="[]")
    projects_json = Column(Text, default="[]")
    raw_text = Column(Text, default="")

    # AI Evaluation fields
    score = Column(Float, default=0.0)
    status = Column(String(50), default="Manual Review")  # Shortlisted, Rejected, Manual Review
    reasoning = Column(Text, default="")
    matched_skills_json = Column(Text, default="[]")
    missing_skills_json = Column(Text, default="[]")

    # Component-wise score breakdown
    skills_score = Column(Float, default=0.0)
    experience_score = Column(Float, default=0.0)
    project_score = Column(Float, default=0.0)
    education_score = Column(Float, default=0.0)
    semantic_score = Column(Float, default=0.0)

    # AI Provider & Audit metadata
    ai_provider = Column(String(100), default="Local NLP & Embedding Engine")
    analysis_status = Column(String(50), default="SUCCESS")

    # Staged Email Approval & Notification status
    email_status = Column(String(50), default="PENDING_APPROVAL")  # PENDING_APPROVAL, APPROVED, DISPATCHED, SKIPPED
    hr_approved = Column(Boolean, default=False)
    candidate_approved = Column(Boolean, default=False)
    hr_notified = Column(Boolean, default=False)
    candidate_notified = Column(Boolean, default=False)

    created_at = Column(DateTime, default=utc_now)

    job_description = relationship("JobDescriptionDB", back_populates="candidates")
    email_logs = relationship("EmailLogDB", back_populates="candidate", cascade="all, delete-orphan")

    @property
    def email_approval_status(self):
        return self.email_status

    @email_approval_status.setter
    def email_approval_status(self, value):
        self.email_status = value or "PENDING_APPROVAL"

    # Property helpers for JSON serialization
    @property
    def education(self):
        try:
            return json.loads(self.education_json) if self.education_json else []
        except Exception:
            return []

    @education.setter
    def education(self, value):
        self.education_json = json.dumps(value or [])

    @property
    def skills(self):
        try:
            return json.loads(self.skills_json) if self.skills_json else []
        except Exception:
            return []

    @skills.setter
    def skills(self, value):
        self.skills_json = json.dumps(value or [])

    @property
    def experience(self):
        try:
            return json.loads(self.experience_json) if self.experience_json else []
        except Exception:
            return []

    @experience.setter
    def experience(self, value):
        self.experience_json = json.dumps(value or [])

    @property
    def projects(self):
        try:
            return json.loads(self.projects_json) if self.projects_json else []
        except Exception:
            return []

    @projects.setter
    def projects(self, value):
        self.projects_json = json.dumps(value or [])

    @property
    def matched_skills(self):
        try:
            return json.loads(self.matched_skills_json) if self.matched_skills_json else []
        except Exception:
            return []

    @matched_skills.setter
    def matched_skills(self, value):
        self.matched_skills_json = json.dumps(value or [])

    @property
    def missing_skills(self):
        try:
            return json.loads(self.missing_skills_json) if self.missing_skills_json else []
        except Exception:
            return []

    @missing_skills.setter
    def missing_skills(self, value):
        self.missing_skills_json = json.dumps(value or [])


class UploadAttemptDB(Base):
    __tablename__ = "upload_attempts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)
    status = Column(String(50), nullable=False)  # "PROCESSED", "FAILED", "SKIPPED_DUPLICATE", "UNREADABLE"
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)


class EmailLogDB(Base):
    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    job_id = Column(Integer, nullable=True, index=True)
    candidate_name = Column(String(255), default="")
    recipient_email = Column(String(255), nullable=False)
    email_type = Column(String(50), nullable=False)  # "HR_NOTIFICATION" or "CANDIDATE_CONFIRMATION"
    subject = Column(String(500), nullable=False)
    body_html = Column(Text, nullable=False)
    body_preview = Column(Text, default="")
    status = Column(String(50), nullable=False)  # "SENT", "MOCK_SENT", "FAILED", "DUPLICATE_SKIPPED"
    sent_at = Column(DateTime, default=utc_now)

    candidate = relationship("CandidateDB", back_populates="email_logs")

    __table_args__ = (
        Index("idx_email_candidate_type", "candidate_id", "email_type"),
        Index("idx_email_job_recipient_type", "job_id", "recipient_email", "email_type"),
    )


class EmailTemplateDB(Base):
    __tablename__ = "email_templates"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    template_type = Column(String(50), unique=True, nullable=False, index=True)
    # Types: "SHORTLISTED", "REJECTED", "MANUAL_REVIEW", "HR_NOTIFICATION"
    name = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    is_default = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


DEFAULT_EMAIL_TEMPLATES = {
    "SHORTLISTED": {
        "name": "Shortlisted Candidate Invitation",
        "subject": "Application Shortlisted – {{job_title}} | {{company_name}}",
        "body": """Dear {{candidate_name}},

Thank you for applying for the {{job_title}} position at {{company_name}}.

We are pleased to inform you that your profile has been shortlisted for the next stage of our recruitment process.

Our HR team will contact you shortly regarding the next steps.

Congratulations!

Best Regards,
{{hr_name}}
{{company_name}}""",
    },
    "REJECTED": {
        "name": "Candidate Rejection Notice",
        "subject": "Update regarding your application for {{job_title}} at {{company_name}}",
        "body": """Dear {{candidate_name}},

Thank you for taking the time to apply for the {{job_title}} position at {{company_name}} and for sharing your experience with us.

After careful review of all applicants, we regret to inform you that we will not be moving forward with your candidacy for this role. We received an exceptionally competitive volume of applications and have prioritized candidates whose specific experience more closely aligns with our current requirements.

We truly appreciate your interest in our team and encourage you to review future openings on our careers page. We will keep your profile in our talent network should a more suitable opening emerge.

We wish you every success in your ongoing job search and career.

Best regards,
{{hr_name}}
Recruitment Operations
{{company_name}}""",
    },
    "MANUAL_REVIEW": {
        "name": "Manual Review Alert (HR Notification)",
        "subject": "⚠️ Review Required: Candidate {{candidate_name}} for {{job_title}} (Score: {{matching_score}}%)",
        "body": """Hello {{hr_name}},

Candidate {{candidate_name}} has completed AI screening for the {{job_title}} role and has been routed to Manual Review for your assessment.

Candidate Profile Summary:
• Candidate: {{candidate_name}}
• Match Score: {{matching_score}}%
• Verified Skills: {{technical_skills}}
• Experience: {{experience}}
• Routing Rationale: {{screening_reason}}

Action Requested:
Please log in to the recruitment dashboard, review the candidate's CV and skill analysis, and record your hiring decision.

Talent Operations Team
{{company_name}}""",
    },
    "HR_NOTIFICATION": {
        "name": "HR Screening Summary Alert",
        "subject": "🎯 Candidate Screening Summary: {{candidate_name}} ({{matching_score}}%) - {{job_title}}",
        "body": """Hello Recruitment Team,

A new candidate screening evaluation has been recorded for {{job_title}}.

Candidate Summary:
• Full Name: {{candidate_name}}
• Match Score: {{matching_score}}%
• Core Skills: {{technical_skills}}
• Experience Summary: {{experience}}
• Screening Rationale: {{screening_reason}}

Status: Approved & Shortlisted for Interview Coordination.

Please review the candidate card in the recruitment platform to initiate next steps.

Automated ATS Dispatch
{{company_name}}""",
    },
}



def safe_migrate_columns():
    """Safely migrate any missing columns to existing SQLite database without losing data."""
    try:
        with engine.connect() as conn:
            # 1. Candidate table columns
            result = conn.execute(text("PRAGMA table_info(candidates)")).fetchall()
            existing_cols = {row[1] for row in result}

            new_columns = [
                ("content_hash", "VARCHAR(64)"),
                ("skills_score", "FLOAT DEFAULT 0.0"),
                ("experience_score", "FLOAT DEFAULT 0.0"),
                ("project_score", "FLOAT DEFAULT 0.0"),
                ("education_score", "FLOAT DEFAULT 0.0"),
                ("semantic_score", "FLOAT DEFAULT 0.0"),
                ("ai_provider", "VARCHAR(100) DEFAULT 'Local NLP & Embedding Engine'"),
                ("analysis_status", "VARCHAR(50) DEFAULT 'SUCCESS'"),
                ("email_status", "VARCHAR(50) DEFAULT 'PENDING_APPROVAL'"),
                ("hr_approved", "BOOLEAN DEFAULT 0"),
                ("candidate_approved", "BOOLEAN DEFAULT 0"),
                ("hr_notified", "BOOLEAN DEFAULT 0"),
                ("candidate_notified", "BOOLEAN DEFAULT 0"),
            ]

            for col_name, col_type in new_columns:
                if col_name not in existing_cols:
                    logger.info(f"Adding column '{col_name}' to candidates table...")
                    conn.execute(text(f"ALTER TABLE candidates ADD COLUMN {col_name} {col_type}"))

            # 2. JobDescription table columns
            job_result = conn.execute(text("PRAGMA table_info(job_descriptions)")).fetchall()
            job_cols = {row[1] for row in job_result}
            if "mandatory_skills_json" not in job_cols:
                logger.info("Adding column 'mandatory_skills_json' to job_descriptions table...")
                conn.execute(text("ALTER TABLE job_descriptions ADD COLUMN mandatory_skills_json TEXT DEFAULT '[]'"))

            # 3. EmailLog table columns
            email_result = conn.execute(text("PRAGMA table_info(email_logs)")).fetchall()
            email_cols = {row[1] for row in email_result}
            if "job_id" not in email_cols:
                logger.info("Adding column 'job_id' to email_logs table...")
                conn.execute(text("ALTER TABLE email_logs ADD COLUMN job_id INTEGER"))

            conn.commit()
    except Exception as e:
        logger.debug(f"Column migration check note: {e}")


def init_db():
    Base.metadata.create_all(bind=engine)
    safe_migrate_columns()
    seed_default_templates()


def seed_default_templates(session=None):
    """Seed initial email templates if not present in the database."""
    close_session = False
    if session is None:
        session = SessionLocal()
        close_session = True
    try:
        for t_type, data in DEFAULT_EMAIL_TEMPLATES.items():
            existing = session.query(EmailTemplateDB).filter(EmailTemplateDB.template_type == t_type).first()
            if not existing:
                template = EmailTemplateDB(
                    template_type=t_type,
                    name=data["name"],
                    subject=data["subject"],
                    body=data["body"],
                    is_default=True,
                )
                session.add(template)
        session.commit()
    except Exception as e:
        session.rollback()
        logger.warning(f"Error seeding default email templates: {e}")
    finally:
        if close_session:
            session.close()



def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
