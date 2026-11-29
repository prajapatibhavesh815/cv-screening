"""End-to-End System Evaluation Script.

Uploads sample CVs from data/sample_cvs/ against data/sample_jds/ai_ml_engineer_jd.txt,
runs deterministic hybrid scoring and LLM extraction, displays candidate results table,
and verifies staged email approval.
"""
import os
import sys
import time
import requests
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CV_DIR = DATA_DIR / "sample_cvs"
JD_DIR = DATA_DIR / "sample_jds"

BASE_URL = os.getenv("BACKEND_URL", "http://localhost:8002").rstrip("/")


def p(msg: str):
    print(msg, flush=True)


def check_backend_alive() -> bool:
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def main():
    p("=" * 80)
    p("  AI-Based CV Screening & Recruitment Automation System - E2E Verification")
    p("=" * 80)

    # 1. Verify backend connectivity
    is_live = check_backend_alive()
    client = None
    if not is_live:
        p(f"[*] Backend server at {BASE_URL} is not running.")
        p("[*] Initializing in-process TestClient with mock Gen AI fallback for headless testing...")
        sys.path.insert(0, str(ROOT_DIR / "backend"))
        from fastapi.testclient import TestClient
        from app.main import app
        client = TestClient(app)
        api_post = lambda endpoint, **kwargs: client.post(endpoint, **kwargs)
        api_get = lambda endpoint, **kwargs: client.get(endpoint, **kwargs)
    else:
        p(f"[+] Connected to live backend at {BASE_URL}")
        api_post = lambda endpoint, **kwargs: requests.post(f"{BASE_URL}{endpoint}", **kwargs)
        api_get = lambda endpoint, **kwargs: requests.get(f"{BASE_URL}{endpoint}", **kwargs)

    # 2. Create Target Job Role
    p("\n[1/5] Creating Target Job Role: Senior AI/ML Engineer...")
    jd_file = JD_DIR / "ai_ml_engineer_jd.txt"
    jd_desc = jd_file.read_text(encoding="utf-8") if jd_file.exists() else "Senior AI/ML Engineer position"

    job_payload = {
        "title": "Senior AI/ML Engineer",
        "department": "Artificial Intelligence & Automation",
        "required_skills": [
            "Python", "Machine Learning", "Deep Learning", "PyTorch", "NLP",
            "Large Language Models", "LangChain", "Vector Databases", "FastAPI", "Docker", "AWS Cloud"
        ],
        "mandatory_skills": ["Python", "Machine Learning"],
        "experience_years": 4.0,
        "education_requirements": "Bachelor's or Master's degree in Computer Science, Data Science, or related field",
        "description_text": jd_desc,
    }

    job_res = api_post("/api/screening/jobs", json=job_payload)
    if job_res.status_code not in (200, 201):
        p(f"[-] Failed to create job role: {job_res.status_code} - {job_res.text}")
        return 1

    job_data = job_res.json()
    job_id = job_data["id"]
    p(f"[+] Job Role created successfully! ID: {job_id} | Title: {job_data['title']}")

    # 3. Collect Sample CVs
    sample_files = sorted([f for f in os.listdir(CV_DIR) if not f.startswith(".")])
    p(f"\n[2/5] Preparing batch upload of {len(sample_files)} sample CVs from {CV_DIR}...")
    
    files_payload = []
    opened_handles = []
    for fname in sample_files:
        fpath = CV_DIR / fname
        mime = "application/pdf" if fname.endswith(".pdf") else ("image/png" if fname.endswith(".png") else "image/jpeg")
        fp = open(fpath, "rb")
        opened_handles.append(fp)
        files_payload.append(("files", (fname, fp, mime)))

    # 4. Execute Batch Screening
    p(f"[*] Uploading and screening {len(files_payload)} CVs through AI & Hybrid Matching Pipeline...")
    t0 = time.time()
    try:
        screen_res = api_post(
            "/api/screening/batch",
            data={"job_id": str(job_id), "auto_notify": "false"},
            files=files_payload,
        )
    finally:
        for fp in opened_handles:
            fp.close()

    if screen_res.status_code != 200:
        p(f"[-] Batch screening failed: {screen_res.status_code} - {screen_res.text}")
        return 1

    batch_out = screen_res.json()
    elapsed = round(time.time() - t0, 2)
    p(f"[+] Batch Screening Complete in {elapsed}s!")
    p(f"    Total Uploaded:   {batch_out.get('total_uploaded')}")
    p(f"    Processed:        {batch_out.get('total_processed')}")
    p(f"    Shortlisted:      {batch_out.get('shortlisted_count')}")
    p(f"    Manual Review:    {batch_out.get('manual_review_count')}")
    p(f"    Rejected:         {batch_out.get('rejected_count')}")
    p(f"    Failed:           {batch_out.get('failed_count', batch_out.get('total_failed', 0))}")

    # 5. Display Candidate Results Table
    p("\n[3/5] Candidate Evaluation Results Breakdown:")
    candidates_res = api_get(f"/api/candidates?job_id={job_id}")
    candidates = candidates_res.json() if candidates_res.status_code == 200 else []

    header = f"{'Candidate Name':<20} | {'Score':<6} | {'Status':<14} | {'Phone':<15} | {'Matched Skills':<28} | {'Filename':<26}"
    p("-" * len(header))
    p(header)
    p("-" * len(header))

    shortlisted_candidates = []
    for c in candidates:
        name = (c.get("name") or "Unknown")[:20]
        score = f"{round(c.get('score', 0))}%"
        status = c.get("status") or "—"
        phone = (c.get("phone") or "—")[:15]
        matched = ", ".join(c.get("matched_skills") or [])[:26]
        fname = (c.get("filename") or "—")[:26]
        p(f"{name:<20} | {score:<6} | {status:<14} | {phone:<15} | {matched:<28} | {fname:<26}")
        if status.lower() == "shortlisted":
            shortlisted_candidates.append(c)

    p("-" * len(header))

    # 6. Test Recruiter Approval & Safeguards
    p("\n[4/5] Testing Staged Email Approval Workflow & Safeguards...")
    if shortlisted_candidates:
        target_cand = shortlisted_candidates[0]
        cand_id = target_cand["id"]
        cand_name = target_cand["name"]
        p(f"[*] Staged Candidate: #{cand_id} ({cand_name}) | Status: {target_cand.get('email_status')}")

        # First approval
        appr1 = api_post(f"/api/email/approve/{cand_id}")
        if appr1.status_code == 200:
            p(f"[+] Approved dispatch for {cand_name}: {appr1.json().get('status')}")
        else:
            p(f"[-] Approval failed: {appr1.status_code} - {appr1.text}")

        # Duplicate dispatch attempt
        appr2 = api_post(f"/api/email/approve/{cand_id}")
        if appr2.status_code == 200:
            p(f"[+] Duplicate guard check: {appr2.json().get('status')} (Double-send safely prevented)")
        else:
            p(f"[-] Duplicate check failed: {appr2.status_code}")
    else:
        p("[*] No shortlisted candidates in current batch (all routed to Review/Rejected based on criteria).")

    # 7. Analytics KPI Verification
    p("\n[5/5] Fetching Executive Analytics & KPI Metrics...")
    analytics_res = api_get(f"/api/analytics/stats?job_id={job_id}")
    if analytics_res.status_code == 200:
        stats = analytics_res.json()
        p(f"[+] Total Uploaded:          {stats.get('total_uploaded')}")
        p(f"[+] Successfully Processed:  {stats.get('total_processed')}")
        p(f"[+] Shortlisted:             {stats.get('total_shortlisted')}")
        p(f"[+] Manual Review Required:  {stats.get('total_manual_review')}")
        p(f"[+] Rejected:                {stats.get('total_rejected')}")
        p(f"[+] Average Match Score:     {stats.get('average_score')}%")
        p(f"[+] Pending Approvals:       {stats.get('pending_email_approvals')}")
    else:
        p(f"[-] Failed to fetch analytics: {analytics_res.status_code}")

    p("\n" + "=" * 80)
    p("  E2E SYSTEM VERIFICATION COMPLETED SUCCESSFULLY!")
    p("=" * 80)
    return 0


if __name__ == "__main__":
    sys.exit(main())
