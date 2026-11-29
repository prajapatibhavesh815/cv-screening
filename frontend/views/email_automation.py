from typing import Optional

try:
    from frontend.components.email_manager import render_email_manager
except ImportError:
    from components.email_manager import render_email_manager


def render_email_automation(selected_job_id: Optional[int] = None, selected_job: Optional[dict] = None):
    """Render automated email notifications dispatch and activity logs."""
    render_email_manager(selected_job_id=selected_job_id)


render = render_email_automation
