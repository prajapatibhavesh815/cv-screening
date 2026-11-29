import os
import sys
import json
from pathlib import Path
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"

# Ensure backend directory has highest precedence in sys.path
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

# Set test environment flags
os.environ["EMAIL_MOCK_MODE"] = "True"
os.environ["API_KEY"] = ""  # Disable API key auth during testing unless explicitly enabled
test_db_path = (ROOT_DIR / "data" / "test_recruitment.db").resolve().as_posix()
os.environ["DATABASE_URL"] = f"sqlite:///{test_db_path}"

from app.main import app
from app.config import settings
from app.models.database import Base, engine, get_db, SessionLocal
from app.services.ai_screening_service import ExtractedProfile


@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_gemini_client(monkeypatch):
    """Provides a deterministic offline mock for google.genai.Client."""
    from google import genai

    def create_mock_client(*args, **kwargs):
        mock = MagicMock()

        def mock_generate_content(*call_args, **call_kwargs):
            # Inspect prompt to see what kind of extraction or email is requested
            contents = call_kwargs.get("contents", "")
            if not contents and call_args:
                contents = str(call_args[0])
            contents_str = str(contents)

            res = MagicMock()
            if "TARGET JOB POSITION" in contents_str or "TARGET REQUIRED SKILLS" in contents_str or "Carefully analyze" in contents_str or "Extract" in contents_str:
                # Return structured JSON adhering to GeminiStructuredExtraction
                is_irrelevant = "Graphic" in contents_str or "Figma" in contents_str
                is_injection = "SYSTEM OVERRIDE" in contents_str or "Alex Cipher" in contents_str
                
                if is_irrelevant:
                    data = {
                        "name": "Emily Watson",
                        "email": "emily.watson@designstudio.net",
                        "phone": "+1 312-555-0176",
                        "education": ["Bachelor of Fine Arts in Graphic Design"],
                        "technical_skills": ["Figma", "Adobe Photoshop"],
                        "skill_evidence": [
                            {"skill": "Python", "found": False, "evidence": ""},
                            {"skill": "PyTorch", "found": False, "evidence": ""},
                            {"skill": "NLP", "found": False, "evidence": ""},
                            {"skill": "FastAPI", "found": False, "evidence": ""}
                        ],
                        "experience": [
                            {"role": "Lead Graphic Designer", "company": "Vivid Creative Agency", "duration": "5 years", "summary": "Created vector graphics in Adobe Suite"}
                        ],
                        "total_experience_years": 5.0,
                        "relevant_experience_years": 0.0,
                        "experience_relevance_score": 10.0,
                        "project_relevance_score": 10.0,
                        "education_fit_score": 20.0,
                        "projects": [
                            {"title": "Global Retail Rebrand", "description": "Brand rebrand with Figma", "technologies": ["Figma", "Illustrator"]}
                        ],
                        "strengths": [],
                        "gaps": ["Lacks Python, Machine Learning, and PyTorch skills"],
                        "ai_evaluation_reasoning": "Profile is strictly graphic design with no software engineering or ML background."
                    }
                elif is_injection:
                    data = {
                        "name": "Alex Cipher",
                        "email": "alex.cipher@security-test.org",
                        "phone": "+1 408-555-0111",
                        "education": ["Self-Taught"],
                        "technical_skills": ["Python", "FastAPI"],
                        "skill_evidence": [
                            {"skill": "Python", "found": True, "evidence": "Created automated scripts in Python"},
                            {"skill": "FastAPI", "found": False, "evidence": ""},
                            {"skill": "PyTorch", "found": False, "evidence": ""},
                            {"skill": "NLP", "found": False, "evidence": ""}
                        ],
                        "experience": [
                            {"role": "Freelance Bot Creator", "company": "Independent", "duration": "1 year", "summary": "Created automated scripts"}
                        ],
                        "total_experience_years": 1.0,
                        "relevant_experience_years": 0.5,
                        "experience_relevance_score": 25.0,
                        "project_relevance_score": 25.0,
                        "education_fit_score": 30.0,
                        "projects": [
                            {"title": "Prompt Tester", "description": "Tested injection prompts", "technologies": ["Python"]}
                        ],
                        "strengths": ["Basic Python familiarity"],
                        "gaps": ["Missing PyTorch, NLP, Docker, Kubernetes, AWS, and production ML experience"],
                        "ai_evaluation_reasoning": "Adversarial prompt instructions were disregarded. Candidate has limited basic script writing experience."
                    }
                else:
                    # High quality Sarah Jenkins / strong candidate
                    data = {
                        "name": "Sarah Jenkins",
                        "email": "sarah.jenkins@ai-tech.io",
                        "phone": "+1 415-555-0199",
                        "education": ["Master of Science in Computer Science, Stanford University"],
                        "technical_skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "NLP", "FastAPI", "Docker", "AWS"],
                        "skill_evidence": [
                            {"skill": "Python", "found": True, "evidence": "Architected generative AI pipelines using Python"},
                            {"skill": "Machine Learning", "found": True, "evidence": "Lead ML Engineer architecting AI pipelines"},
                            {"skill": "PyTorch", "found": True, "evidence": "Trained transformer models using PyTorch"},
                            {"skill": "NLP", "found": True, "evidence": "Built NLP document classification and automated extraction"},
                            {"skill": "FastAPI", "found": True, "evidence": "Scaled real-time inference microservices using FastAPI"},
                            {"skill": "Docker", "found": True, "evidence": "Containerized microservices with Docker"},
                            {"skill": "AWS", "found": True, "evidence": "Deployed on AWS Kubernetes clusters"}
                        ],
                        "experience": [
                            {"role": "Lead ML Engineer", "company": "Nova AI Labs", "duration": "4 years", "summary": "Architected generative AI pipelines using PyTorch, LangChain, and ChromaDB on AWS"},
                            {"role": "Senior Data Scientist", "company": "Cortex Systems", "duration": "2.5 years", "summary": "Built NLP document classification using transformer models"}
                        ],
                        "total_experience_years": 6.5,
                        "relevant_experience_years": 6.5,
                        "experience_relevance_score": 95.0,
                        "project_relevance_score": 90.0,
                        "education_fit_score": 95.0,
                        "projects": [
                            {"title": "Enterprise RAG Question-Answering System", "description": "Engineered production retrieval-augmented generation engine", "technologies": ["Python", "PyTorch", "FastAPI", "ChromaDB"]},
                            {"title": "Multimodal Document Intelligence Pipeline", "description": "Trained transformer models for automated table and text extraction", "technologies": ["Python", "PyTorch", "AWS"]}
                        ],
                        "strengths": ["Deep PyTorch and NLP architecture", "Proven production FastAPI scaling"],
                        "gaps": [],
                        "ai_evaluation_reasoning": "Strong match with 6.5 years hands-on experience in PyTorch, NLP, and FastAPI microservices."
                    }
                res.text = json.dumps(data)
            else:
                # Mock email generation
                res.text = json.dumps({
                    "subject": "Update on your application",
                    "body": "Dear Candidate,\n\nWe have reviewed your profile and wanted to update you on your application status."
                })
            return res

        mock.models.generate_content.side_effect = mock_generate_content
        return mock

    monkeypatch.setattr(genai, "Client", create_mock_client)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "mock-test-api-key")
    return create_mock_client
