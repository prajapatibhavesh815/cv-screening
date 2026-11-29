from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict


class CandidateStatus(str, Enum):
    SHORTLISTED = "Shortlisted"
    REJECTED = "Rejected"
    MANUAL_REVIEW = "Manual Review"


class EmailApprovalStatus(str, Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    DISPATCHED = "DISPATCHED"
    SKIPPED = "SKIPPED"


class JobDescriptionBase(BaseModel):
    title: str = Field(..., description="Job Position Title (e.g. Senior AI/ML Engineer)")
    department: Optional[str] = Field(default="Engineering", description="Department")
    required_skills: List[str] = Field(default_factory=list, description="List of required technical skills")
    mandatory_skills: Optional[List[str]] = Field(default_factory=list, description="List of strictly mandatory technical skills")
    experience_years: Optional[float] = Field(default=0.0, description="Minimum years of experience")
    education_requirements: Optional[str] = Field(default="", description="Education requirement")
    description_text: str = Field(..., description="Complete Job Description Text")


class JobDescriptionCreate(JobDescriptionBase):
    pass


class JobDescriptionResponse(JobDescriptionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class ExtractedProfile(BaseModel):
    name: str = Field(default="Unknown Candidate", description="Full Candidate Name")
    email: Optional[str] = Field(default="", description="Candidate Email Address")
    phone: Optional[str] = Field(default="", description="Contact Phone Number")
    education: List[str] = Field(default_factory=list, description="Degrees and Institutions")
    skills: List[str] = Field(default_factory=list, description="Technical and Domain Skills")
    experience: List[Union[str, Dict[str, Any]]] = Field(default_factory=list, description="Roles, Companies and Duration")
    projects: List[Union[str, Dict[str, Any]]] = Field(default_factory=list, description="Key Projects and Descriptions")
    raw_text_snippet: Optional[str] = Field(default="", description="Sample snippet of extracted text")


class CandidateEvaluation(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0, description="Overall matching score (0-100)")
    status: CandidateStatus = Field(..., description="Shortlisted, Rejected, or Manual Review")
    reasoning: str = Field(..., description="Justification and explanation of evaluation")
    skills_match_score: float = Field(default=0.0, description="Score for technical skills (0-100)")
    experience_match_score: float = Field(default=0.0, description="Score for relevant experience (0-100)")
    project_match_score: float = Field(default=0.0, description="Score for projects alignment (0-100)")
    education_match_score: float = Field(default=0.0, description="Score for qualification (0-100)")
    semantic_relevance_score: float = Field(default=0.0, description="Sentence-Transformers semantic similarity (0-100)")
    matched_skills: List[str] = Field(default_factory=list, description="Matched skills with JD")
    missing_skills: List[str] = Field(default_factory=list, description="Skills required in JD but missing in CV")


class CandidateBase(BaseModel):
    filename: str
    file_type: str
    file_path: str


class CandidateResponse(CandidateBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    name: str
    email: str
    phone: str
    education: List[str]
    skills: List[str]
    experience: List[Dict[str, Any]]
    projects: List[Dict[str, Any]]
    score: float
    status: CandidateStatus
    reasoning: str
    matched_skills: List[str]
    missing_skills: List[str]

    # Component scores
    skills_score: float = 0.0
    experience_score: float = 0.0
    project_score: float = 0.0
    education_score: float = 0.0
    semantic_score: float = 0.0

    # AI Provider & Audit
    ai_provider: str = "Local NLP & Embedding Engine"
    analysis_status: str = "SUCCESS"

    # Staged Notification & Approval Status
    email_status: str = "PENDING_APPROVAL"
    email_approval_status: Optional[str] = "PENDING_APPROVAL"
    hr_approved: bool = False
    candidate_approved: bool = False
    hr_notified: bool = False
    candidate_notified: bool = False
    content_hash: Optional[str] = None
    created_at: datetime


class CandidateStatusUpdate(BaseModel):
    status: CandidateStatus
    notes: Optional[str] = None


class BatchScreeningResponse(BaseModel):
    job_id: int
    total_uploaded: int
    total_processed: int
    shortlisted_count: int
    rejected_count: int
    manual_review_count: int
    failed_count: int = 0
    total_failed: int = 0
    skipped_count: int = 0
    errors: List[Dict[str, str]] = Field(default_factory=list)
    candidates: List[CandidateResponse]
    processing_time_seconds: float


class EmailNotificationRequest(BaseModel):
    candidate_ids: Optional[List[int]] = Field(default=None, description="Specific candidate IDs or None for all shortlisted")
    job_id: Optional[int] = Field(default=None, description="Screening run / Job ID")
    notify_hr: bool = True
    notify_candidate: bool = True
    force_resend: bool = False


class EmailApprovalRequest(BaseModel):
    candidate_id: int = Field(..., description="Target candidate ID")
    approve_hr: bool = Field(default=True, description="Approve sending HR internal notification")
    approve_candidate: bool = Field(default=True, description="Approve sending candidate confirmation")
    force_resend: bool = Field(default=False, description="Resend if already dispatched")


class EmailLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    candidate_id: int
    candidate_name: str
    recipient_email: str
    email_type: str  # "HR_NOTIFICATION" or "CANDIDATE_CONFIRMATION"
    subject: str
    body_preview: str
    status: str  # "SENT", "MOCK_SENT", "FAILED", "DUPLICATE_SKIPPED"
    sent_at: datetime


class DashboardStats(BaseModel):
    total_uploaded: int
    total_processed: int
    total_shortlisted: int
    total_rejected: int
    total_manual_review: int
    total_failed: int = 0
    average_score: float
    emails_sent_hr: int
    emails_sent_candidates: int
    pending_email_approvals: int = 0
    recent_candidates: List[CandidateResponse]


# ------------------ Email Template & Editor Schemas ------------------
class EmailTemplateBase(BaseModel):
    template_type: str = Field(..., description="SHORTLISTED, REJECTED, MANUAL_REVIEW, or HR_NOTIFICATION")
    name: str = Field(..., description="Descriptive template name")
    subject: str = Field(..., description="Subject line template with optional placeholders")
    body: str = Field(..., description="Email body template with optional placeholders")


class EmailTemplateUpdate(BaseModel):
    name: Optional[str] = None
    subject: str
    body: str


class EmailTemplateResponse(EmailTemplateBase):
    id: int
    is_default: bool = False
    updated_at: Optional[datetime] = None
    model_config = {"from_attributes": True}


class AIEmailGenerateRequest(BaseModel):
    candidate_id: int
    email_type: str = Field("SHORTLISTED", description="SHORTLISTED, REJECTED, MANUAL_REVIEW, HR_NOTIFICATION")
    company_name: Optional[str] = "TalentAI"
    hr_name: Optional[str] = "Recruitment Team"


class AIEmailGenerateResponse(BaseModel):
    subject: str
    body: str
    email_type: str
    candidate_id: int
    ai_provider: str
    status: str


class EmailPreviewRequest(BaseModel):
    candidate_id: int
    subject: str
    body: str
    company_name: Optional[str] = "TalentAI"
    hr_name: Optional[str] = "Recruitment Team"


class EmailPreviewResponse(BaseModel):
    rendered_subject: str
    rendered_body: str
    rendered_html: str
    candidate_email: str
    candidate_name: str
    warnings: List[str] = []


class SendCustomEmailRequest(BaseModel):
    candidate_id: int
    email_type: str = Field("CANDIDATE_CONFIRMATION", description="CANDIDATE_CONFIRMATION, HR_NOTIFICATION, REJECTION_NOTICE, MANUAL_REVIEW_ALERT")
    recipient_email: Optional[str] = None
    subject: str
    body: str
    is_test: bool = False
    force_resend: bool = False
    company_name: Optional[str] = "TalentAI"
    hr_name: Optional[str] = "Recruitment Team"


class SendTestEmailRequest(BaseModel):
    recipient_email: str
    subject: str
    body: str
    candidate_id: Optional[int] = None
    company_name: Optional[str] = "TalentAI"
    hr_name: Optional[str] = "Recruitment Team"

