import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLE_CVS_DIR = BASE_DIR / "data" / "sample_cvs"
SAMPLE_JDS_DIR = BASE_DIR / "data" / "sample_jds"

SAMPLE_CVS_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_JDS_DIR.mkdir(parents=True, exist_ok=True)


def create_pdf_cv(file_name: str, candidate_info: dict):
    """Generate a clean, professional PDF CV using ReportLab."""
    pdf_path = SAMPLE_CVS_DIR / file_name
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "NameStyle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a"),
        fontName="Helvetica-Bold",
    )
    contact_style = ParagraphStyle(
        "ContactStyle",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#475569"),
    )
    section_title = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0284c7"),
        fontName="Helvetica-Bold",
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyStyle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )
    bullet_style = ParagraphStyle(
        "BulletStyle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#334155"),
        leftIndent=15,
    )

    story = []

    # Name and Title
    story.append(Paragraph(candidate_info["name"], name_style))
    contact_line = f"Email: {candidate_info['email']} | Phone: {candidate_info['phone']} | Location: {candidate_info.get('location', 'San Francisco, CA')}"
    story.append(Paragraph(contact_line, contact_style))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=10))

    # Professional Summary
    story.append(Paragraph("PROFESSIONAL SUMMARY", section_title))
    story.append(Paragraph(candidate_info["summary"], body_style))
    story.append(Spacer(1, 8))

    # Technical Skills
    story.append(Paragraph("TECHNICAL SKILLS", section_title))
    skills_text = f"<b>Core Skills:</b> {', '.join(candidate_info['skills'])}"
    story.append(Paragraph(skills_text, body_style))
    story.append(Spacer(1, 8))

    # Experience
    story.append(Paragraph("PROFESSIONAL EXPERIENCE", section_title))
    for exp in candidate_info["experience"]:
        exp_header = f"<b>{exp['role']}</b> | {exp['company']} ({exp['duration']})"
        story.append(Paragraph(exp_header, body_style))
        for point in exp.get("highlights", []):
            story.append(Paragraph(f"• {point}", bullet_style))
        story.append(Spacer(1, 6))

    # Projects
    story.append(Paragraph("FEATURED PROJECTS", section_title))
    for proj in candidate_info.get("projects", []):
        proj_header = f"<b>{proj['title']}</b>"
        story.append(Paragraph(proj_header, body_style))
        story.append(Paragraph(f"• {proj['description']}", bullet_style))
        story.append(Spacer(1, 4))

    # Education
    story.append(Paragraph("EDUCATION", section_title))
    for edu in candidate_info["education"]:
        story.append(Paragraph(f"• {edu}", body_style))

    doc.build(story)
    print(f"Generated PDF CV: {pdf_path.name}")


def create_image_cv(file_name: str, candidate_info: dict):
    """Generate an image CV (PNG) for testing OCR parsing."""
    img_path = SAMPLE_CVS_DIR / file_name
    width, height = 1200, 1600
    img = Image.new("RGB", (width, height), color="#ffffff")
    draw = ImageDraw.Draw(img)

    # Use default font or basic font
    try:
        font_large = ImageFont.truetype("arial.ttf", 36)
        font_med = ImageFont.truetype("arial.ttf", 24)
        font_small = ImageFont.truetype("arial.ttf", 20)
    except Exception:
        font_large = font_med = font_small = ImageFont.load_default()

    y = 50
    # Header bar
    draw.rectangle([(40, 40), (1160, 140)], fill="#0f766e")
    draw.text((60, 55), candidate_info["name"].upper(), fill="#ffffff", font=font_large)
    contact_str = f"Email: {candidate_info['email']} | Phone: {candidate_info['phone']}"
    draw.text((60, 105), contact_str, fill="#ccfbf1", font=font_small)

    y = 170

    def draw_section(title, lines):
        nonlocal y
        draw.text((60, y), title.upper(), fill="#0f766e", font=font_med)
        draw.line([(60, y + 30), (1140, y + 30)], fill="#0f766e", width=2)
        y += 45
        for line in lines:
            draw.text((80, y), line, fill="#1e293b", font=font_small)
            y += 30
        y += 20

    draw_section("Professional Summary", [candidate_info["summary"][:110], candidate_info["summary"][110:220]])
    draw_section("Technical Skills", [f"Skills: {', '.join(candidate_info['skills'][:8])}", f"Tools: {', '.join(candidate_info['skills'][8:])}"])

    exp_lines = []
    for exp in candidate_info["experience"]:
        exp_lines.append(f"{exp['role']} - {exp['company']} ({exp['duration']})")
        for h in exp.get("highlights", [])[:2]:
            exp_lines.append(f"  * {h[:100]}")
    draw_section("Work Experience", exp_lines)

    proj_lines = []
    for proj in candidate_info.get("projects", []):
        proj_lines.append(f"{proj['title']}: {proj['description'][:100]}")
    draw_section("Key Projects", proj_lines)

    draw_section("Education & Qualifications", candidate_info["education"])

    img.save(img_path)
    print(f"Generated Image CV: {img_path.name}")


def generate_sample_data():
    # ---------------------------------------------------------
    # 1. SAMPLE JOB DESCRIPTIONS
    # ---------------------------------------------------------
    jd_ai = """Job Title: Senior AI/ML Engineer
Department: Artificial Intelligence & Automation
Location: Remote / Hybrid
Experience Required: 4+ years of relevant experience
Educational Qualification: Bachelor's or Master's degree in Computer Science, Data Science, or related field

Role Overview:
We are seeking an experienced Senior AI/ML Engineer to lead the design and deployment of machine learning and generative AI systems. The candidate will build scalable NLP pipelines, fine-tune LLMs, integrate vector databases, and architect production-grade microservices.

Required Technical Skills:
- Python (Expert proficiency)
- Machine Learning, Deep Learning, Natural Language Processing (NLP)
- PyTorch or TensorFlow, Scikit-Learn
- Large Language Models (LLM), Generative AI, LangChain, RAG architecture
- Vector Databases (Pinecone, ChromaDB)
- FastAPI or Flask for AI Model Deployment
- Docker, Kubernetes, AWS Cloud
- Git, CI/CD, MLOps best practices

Key Responsibilities:
- Design, train, and deploy production NLP and GenAI pipelines.
- Integrate OCR and document analysis pipelines for enterprise data extraction.
- Collaborate with software engineers to expose models via clean FastAPI REST microservices.
- Optimize model inference latency and accuracy.
"""

    jd_web = """Job Title: Fullstack Python & React Developer
Department: Engineering
Location: Remote
Experience Required: 3+ years of experience
Educational Qualification: Bachelor's Degree in Computer Science or IT

Role Overview:
Looking for a Fullstack Developer proficient in Python (FastAPI/Django) and React.js to build cloud-native enterprise web applications with clean REST APIs and database management.

Required Technical Skills:
- Python, FastAPI, Django
- JavaScript, TypeScript, React, HTML, CSS
- PostgreSQL, MySQL, Redis
- Docker, Git, Linux, AWS
"""

    with open(SAMPLE_JDS_DIR / "ai_ml_engineer_jd.txt", "w", encoding="utf-8") as f:
        f.write(jd_ai)
    with open(SAMPLE_JDS_DIR / "fullstack_python_jd.txt", "w", encoding="utf-8") as f:
        f.write(jd_web)
    print("Sample Job Descriptions created.")

    # ---------------------------------------------------------
    # 2. SAMPLE CANDIDATES
    # ---------------------------------------------------------

    # Candidate 1: Strong AI Lead (Expected: SHORTLISTED >= 85%)
    cand1 = {
        "name": "Dr. Sarah Jenkins",
        "email": "sarah.jenkins.ai@example.com",
        "phone": "+1 (555) 234-8901",
        "summary": "Accomplished Senior AI/ML Engineer with 5+ years of experience in Natural Language Processing, Large Language Models (LLMs), RAG pipelines, and PyTorch. Proven track record deploying FastAPI microservices on AWS with Docker.",
        "skills": ["Python", "Machine Learning", "Deep Learning", "NLP", "LLM", "Generative AI", "PyTorch", "LangChain", "FastAPI", "Docker", "AWS", "Scikit-Learn", "Vector Database", "ChromaDB"],
        "experience": [
            {
                "role": "Lead Machine Learning Engineer",
                "company": "Cognitive AI Solutions",
                "duration": "2021 - Present (4 years)",
                "highlights": [
                    "Architected enterprise RAG system utilizing LangChain, PyTorch, and ChromaDB processing 1M+ queries/month.",
                    "Engineered FastAPI microservices deployed on AWS EKS with Docker containerization.",
                    "Boosted document extraction accuracy by 35% through custom OCR and fine-tuned Transformer models."
                ]
            },
            {
                "role": "AI Research Engineer",
                "company": "DeepTech Labs",
                "duration": "2019 - 2021 (2 years)",
                "highlights": [
                    "Developed text classification and entity extraction models using Scikit-Learn and HuggingFace.",
                    "Built automated MLOps pipelines using Git and Docker."
                ]
            }
        ],
        "projects": [
            {"title": "Enterprise RAG Document Intelligence", "description": "Production GenAI assistant integrating OCR, vector search, and LLMs for automated contract parsing."},
            {"title": "Real-time NLP Inference Engine", "description": "High-throughput FastAPI inference server handling 500 req/sec with low latency."}
        ],
        "education": [
            "M.S. in Computer Science (Artificial Intelligence) - Stanford University",
            "B.Tech in Computer Science - University of California, Berkeley"
        ]
    }
    create_pdf_cv("cv_1_sarah_jenkins_ai_lead.pdf", cand1)

    # Candidate 2: Strong Mid-level Python ML Dev (Expected: SHORTLISTED >= 75%)
    cand2 = {
        "name": "Alex Rivera",
        "email": "alex.rivera.dev@example.com",
        "phone": "+1 (555) 412-9087",
        "summary": "AI/ML Developer with 4 years of hands-on experience building machine learning workflows, FastAPI backends, and NLP pipelines using Python, PyTorch, and Scikit-Learn. Passionate about LLMs and MLOps.",
        "skills": ["Python", "Machine Learning", "NLP", "PyTorch", "Scikit-Learn", "FastAPI", "Docker", "Git", "PostgreSQL", "Generative AI", "LangChain", "Linux"],
        "experience": [
            {
                "role": "Machine Learning Engineer",
                "company": "Nexis Data Systems",
                "duration": "2021 - 2025 (4 years)",
                "highlights": [
                    "Implemented customer sentiment analysis and NLP pipelines in PyTorch and Scikit-Learn.",
                    "Created scalable RESTful APIs with FastAPI and deployed containers via Docker.",
                    "Designed automated document classification tools using Python and OCR."
                ]
            }
        ],
        "projects": [
            {"title": "Automated CV Screening Tool", "description": "Developed NLP matching system using cosine similarity and sentence embeddings with FastAPI backend."},
            {"title": "Semantic Search Engine", "description": "Vector search engine powered by LangChain and PostgreSQL pgvector."}
        ],
        "education": [
            "B.Tech in Computer Science & Engineering - State University (2021)"
        ]
    }
    create_pdf_cv("cv_2_alex_rivera_python_ml.pdf", cand2)

    # Candidate 3: Fresher / Junior ML Enthusiast (Expected: MANUAL REVIEW 50-74%)
    cand3 = {
        "name": "Rohan Patel",
        "email": "rohan.patel.academic@example.com",
        "phone": "+91 98765 43210",
        "summary": "Recent Computer Science graduate with strong academic foundation in Machine Learning and Python. Built several university projects in NLP and computer vision. Eager to contribute to production AI teams.",
        "skills": ["Python", "Machine Learning", "Scikit-Learn", "Pandas", "NumPy", "Git", "SQL", "Flask", "Basic PyTorch"],
        "experience": [
            {
                "role": "AI/ML Intern",
                "company": "Alpha Tech Internships",
                "duration": "6 months (2024)",
                "highlights": [
                    "Assisted in preprocessing text datasets and tuning baseline Scikit-Learn models.",
                    "Built basic web scrapers and exploratory data analysis notebooks."
                ]
            }
        ],
        "projects": [
            {"title": "Resume Skill Parser", "description": "Student project extracting skills using regular expressions and Spacy."},
            {"title": "Stock Price Predictor", "description": "Machine learning model predicting trends using LSTM and Scikit-Learn."}
        ],
        "education": [
            "Bachelor of Engineering (B.E.) in Information Technology - Gujarat Technological University (2024)"
        ]
    }
    create_pdf_cv("cv_3_rohan_patel_junior_fresher.pdf", cand3)

    # Candidate 4: Completely Irrelevant Profile (Expected: REJECTED < 50%)
    cand4 = {
        "name": "Emily Watson",
        "email": "emily.creative.watson@example.com",
        "phone": "+1 (555) 789-1234",
        "summary": "Creative Graphic Designer and Brand Strategist with 6+ years of experience designing brand identities, marketing collateral, UI mockups, and typography. Expert in Adobe Creative Suite.",
        "skills": ["Adobe Photoshop", "Adobe Illustrator", "Figma", "Graphic Design", "Branding", "Typography", "Print Design", "Creative Direction", "Canva"],
        "experience": [
            {
                "role": "Senior Graphic Designer",
                "company": "Vivid Studio Agency",
                "duration": "2019 - Present (6 years)",
                "highlights": [
                    "Designed visual identities for 30+ corporate brands.",
                    "Produced digital advertising campaigns and marketing print brochures.",
                    "Mentored junior visual designers in color theory and layout principles."
                ]
            }
        ],
        "projects": [
            {"title": "Brand Redesign for Retail Chain", "description": "Complete visual identity overhaul including packaging and logo guidelines."},
            {"title": "Social Media Campaign Visuals", "description": "Engaging infographic and visual illustrations for Instagram and LinkedIn."}
        ],
        "education": [
            "Bachelor of Fine Arts (B.F.A.) in Visual Communication & Graphic Design"
        ]
    }
    create_pdf_cv("cv_4_emily_watson_graphic_designer.pdf", cand4)

    # Candidate 5: Scanned Image CV (Expected: SHORTLISTED / HIGH MATCH via OCR)
    cand5 = {
        "name": "Vikram Malhotra",
        "email": "vikram.m.ai@example.com",
        "phone": "+91 99887 76655",
        "summary": "Senior AI Systems Architect with 6+ years experience in Python, PyTorch, Deep Learning, Natural Language Processing, and LLM development. Architected high performance Docker microservices with FastAPI on AWS.",
        "skills": ["Python", "Machine Learning", "Deep Learning", "NLP", "PyTorch", "LLM", "Generative AI", "FastAPI", "Docker", "AWS", "LangChain", "Vector Database"],
        "experience": [
            {
                "role": "Senior AI Engineer",
                "company": "Apex Intelligent Systems",
                "duration": "2020 - Present (5 years)",
                "highlights": [
                    "Spearheaded enterprise GenAI and RAG platform with LangChain and PyTorch.",
                    "Built microservices handling 2M API calls monthly using FastAPI and Docker on AWS cloud.",
                    "Supervised NLP model lifecycle from training to production deployment."
                ]
            }
        ],
        "projects": [
            {"title": "Document OCR & Extraction Bot", "description": "Automated OCR pipeline converting multi-format documents into structured JSON."},
            {"title": "Conversational RAG Agent", "description": "Integrated vector search and LLM completion with sub-second response times."}
        ],
        "education": [
            "Master of Technology (M.Tech) in Artificial Intelligence - IIT Bombay",
            "Bachelor of Technology (B.Tech) in Computer Engineering"
        ]
    }
    create_image_cv("cv_5_vikram_malhotra_scanned_ocr.png", cand5)

    # Candidate 6: Borderline Image CV (Expected: MANUAL REVIEW 50-70%)
    cand6 = {
        "name": "David Miller",
        "email": "david.miller.dev@example.com",
        "phone": "+1 (555) 998-3412",
        "summary": "Full Stack Software Engineer with 3 years of web experience in Python and Flask. Recently completed coursework in Machine Learning and Generative AI. Looking to transition into an applied AI role.",
        "skills": ["Python", "Flask", "SQL", "Git", "HTML", "CSS", "Machine Learning", "Pandas", "Scikit-Learn"],
        "experience": [
            {
                "role": "Backend Software Developer",
                "company": "Core Cloud Tech",
                "duration": "2022 - Present (3 years)",
                "highlights": [
                    "Developed backend REST APIs in Python Flask with MySQL databases.",
                    "Collaborated on containerizing services using Docker.",
                    "Experimented with internal AI prototypes using Scikit-Learn."
                ]
            }
        ],
        "projects": [
            {"title": "Basic Sentiment Predictor", "description": "Flask app predicting review sentiment using Scikit-Learn pipeline."},
            {"title": "E-Commerce Web Portal", "description": "Full stack catalog portal with SQL database integration."}
        ],
        "education": [
            "Bachelor of Science (B.Sc) in Computer Science"
        ]
    }
    create_image_cv("cv_6_david_miller_borderline.png", cand6)

    print("All 6 sample CVs generated successfully in data/sample_cvs!")


if __name__ == "__main__":
    generate_sample_data()
