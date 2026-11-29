import os
import requests
from typing import List, Dict, Any, Optional

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8002")
API_KEY = os.getenv("API_KEY", "")


class APIClient:
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.headers = {"X-API-Key": API_KEY} if API_KEY else {}

    def get_system_config(self) -> Optional[Dict[str, Any]]:
        try:
            res = requests.get(f"{self.base_url}/api/system/config", headers=self.headers, timeout=5)
            return res.json() if res.status_code == 200 else None
        except Exception:
            return None

    def check_health(self) -> bool:
        try:
            res = requests.get(f"{self.base_url}/health", timeout=3)
            return res.status_code == 200
        except Exception:
            return False

    # ------------------ Jobs ------------------
    def get_jobs(self) -> List[Dict[str, Any]]:
        try:
            res = requests.get(f"{self.base_url}/api/screening/jobs", headers=self.headers, timeout=10)
            return res.json() if res.status_code == 200 else []
        except Exception:
            return []

    def create_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{self.base_url}/api/screening/jobs", json=job_data, headers=self.headers, timeout=10)
            return res.json() if res.status_code in [200, 201] else None
        except Exception:
            return None

    # ------------------ Screening Batch ------------------
    def upload_and_screen(self, job_id: int, files_data: List[tuple], auto_notify: bool = False) -> Optional[Dict[str, Any]]:
        """
        files_data: list of ('files', (filename, file_bytes, mime_type))
        """
        try:
            data = {"job_id": job_id, "auto_notify": "false"}
            res = requests.post(
                f"{self.base_url}/api/screening/batch",
                data=data,
                files=files_data,
                headers=self.headers,
                timeout=180,
            )
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"Error in upload_and_screen: {e}")
            return None

    # ------------------ Candidates ------------------
    def get_candidates(
        self,
        job_id: Optional[int] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params = {}
        if job_id:
            params["job_id"] = job_id
        if status and status != "All":
            params["status"] = status
        if search:
            params["search"] = search

        try:
            res = requests.get(f"{self.base_url}/api/candidates", params=params, timeout=10)
            return res.json() if res.status_code == 200 else []
        except Exception:
            return []

    def get_candidate(self, candidate_id: int) -> Optional[Dict[str, Any]]:
        try:
            res = requests.get(f"{self.base_url}/api/candidates/{candidate_id}", timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception:
            return None

    def update_candidate_status(self, candidate_id: int, status: str, notes: Optional[str] = None) -> bool:
        try:
            payload = {"status": status, "notes": notes}
            res = requests.patch(f"{self.base_url}/api/candidates/{candidate_id}/status", json=payload, timeout=10)
            return res.status_code == 200
        except Exception:
            return False

    # ------------------ Email ------------------
    def get_pending_emails(self, job_id: Optional[int] = None) -> List[Dict[str, Any]]:
        params = {}
        if job_id:
            params["job_id"] = job_id
        try:
            res = requests.get(f"{self.base_url}/api/email/pending", params=params, timeout=10)
            return res.json() if res.status_code == 200 else []
        except Exception as e:
            print(f"[APIClient] get_pending_emails exception: {e}")
            return []

    def approve_email(
        self,
        candidate_id: int,
        approve_hr: bool = True,
        approve_candidate: bool = True,
        force_resend: bool = False,
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "candidate_id": candidate_id,
                "approve_hr": approve_hr,
                "approve_candidate": approve_candidate,
                "force_resend": force_resend,
            }
            res = requests.post(f"{self.base_url}/api/email/approve", json=payload, timeout=20)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] approve_email exception: {e}")
            return None

    def trigger_notifications(
        self,
        candidate_ids: Optional[List[int]] = None,
        job_id: Optional[int] = None,
        notify_hr: bool = True,
        notify_candidate: bool = True,
        force_resend: bool = False,
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "candidate_ids": candidate_ids,
                "job_id": job_id,
                "notify_hr": notify_hr,
                "notify_candidate": notify_candidate,
                "force_resend": force_resend,
            }
            res = requests.post(f"{self.base_url}/api/email/notify", json=payload, timeout=20)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"Error in trigger_notifications: {e}")
            return None

    def get_email_logs(self, candidate_id: Optional[int] = None, limit: int = 200) -> List[Dict[str, Any]]:
        params = {"limit": limit}
        if candidate_id:
            params["candidate_id"] = candidate_id
        try:
            res = requests.get(f"{self.base_url}/api/email/logs", params=params, timeout=10)
            if res.status_code == 200:
                return res.json()
            print(f"[APIClient] get_email_logs non-200: {res.status_code} - {res.text}")
            return []
        except Exception as e:
            print(f"[APIClient] get_email_logs exception: {e}")
            return []

    def get_email_preview_html(self, log_id: int) -> str:
        try:
            res = requests.get(f"{self.base_url}/api/email/preview/{log_id}", timeout=10)
            return res.text if res.status_code == 200 else ""
        except Exception:
            return ""

    # ------------------ AI Email Generation & Template Editor ------------------
    def generate_ai_email(
        self,
        candidate_id: int,
        email_type: str,
        company_name: str = "TalentAI",
        hr_name: str = "Recruitment Team",
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "candidate_id": candidate_id,
                "email_type": email_type,
                "company_name": company_name,
                "hr_name": hr_name,
            }
            res = requests.post(f"{self.base_url}/api/email/generate-ai", json=payload, timeout=30)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] generate_ai_email error: {e}")
            return None

    def get_email_templates(self) -> List[Dict[str, Any]]:
        try:
            res = requests.get(f"{self.base_url}/api/email/templates", timeout=10)
            return res.json() if res.status_code == 200 else []
        except Exception as e:
            print(f"[APIClient] get_email_templates error: {e}")
            return []

    def get_email_template(self, template_type: str) -> Optional[Dict[str, Any]]:
        try:
            res = requests.get(f"{self.base_url}/api/email/templates/{template_type.upper()}", timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] get_email_template error: {e}")
            return None

    def save_email_template(
        self,
        template_type: str,
        name: str,
        subject: str,
        body: str,
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "template_type": template_type.upper(),
                "name": name,
                "subject": subject,
                "body": body,
            }
            res = requests.post(f"{self.base_url}/api/email/templates", json=payload, timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] save_email_template error: {e}")
            return None

    def reset_email_template(self, template_type: str) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{self.base_url}/api/email/templates/{template_type.upper()}/reset", timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] reset_email_template error: {e}")
            return None

    def render_email_preview(
        self,
        candidate_id: int,
        subject: str,
        body: str,
        company_name: str = "TalentAI",
        hr_name: str = "Recruitment Team",
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "candidate_id": candidate_id,
                "subject": subject,
                "body": body,
                "company_name": company_name,
                "hr_name": hr_name,
            }
            res = requests.post(f"{self.base_url}/api/email/render-preview", json=payload, timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] render_email_preview error: {e}")
            return None

    def send_custom_email(
        self,
        candidate_id: int,
        email_type: str,
        subject: str,
        body: str,
        recipient_email: Optional[str] = None,
        is_test: bool = False,
        force_resend: bool = False,
        company_name: str = "TalentAI",
        hr_name: str = "Recruitment Team",
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "candidate_id": candidate_id,
                "email_type": email_type,
                "subject": subject,
                "body": body,
                "recipient_email": recipient_email,
                "is_test": is_test,
                "force_resend": force_resend,
                "company_name": company_name,
                "hr_name": hr_name,
            }
            res = requests.post(f"{self.base_url}/api/email/send-custom", json=payload, timeout=20)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] send_custom_email error: {e}")
            return None

    def send_test_email(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        candidate_id: Optional[int] = None,
        company_name: str = "TalentAI",
        hr_name: str = "Recruitment Team",
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "recipient_email": recipient_email,
                "subject": subject,
                "body": body,
                "candidate_id": candidate_id,
                "company_name": company_name,
                "hr_name": hr_name,
            }
            res = requests.post(f"{self.base_url}/api/email/send-test", json=payload, timeout=20)
            return res.json() if res.status_code == 200 else None
        except Exception as e:
            print(f"[APIClient] send_test_email error: {e}")
            return None


    # ------------------ Analytics ------------------
    def get_analytics(self, job_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        params = {}
        if job_id:
            params["job_id"] = job_id
        try:
            res = requests.get(f"{self.base_url}/api/analytics/stats", params=params, timeout=10)
            return res.json() if res.status_code == 200 else None
        except Exception:
            return None


client = APIClient()
