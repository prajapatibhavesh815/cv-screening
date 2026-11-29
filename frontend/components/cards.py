import html as _html

try:
    from frontend.utils import svg
except ImportError:
    from utils import svg


def metric_card(label: str, value: int, icon: str, bg: str, fg: str, note: str) -> str:
    """Render SaaS metric card markup."""
    return f"""
        <div class="metric-card">
            <div class="metric-top">
                <span class="metric-label">{label}</span>
                <span class="metric-icon" style="background:{bg};color:{fg};">{svg(icon, fg, 15)}</span>
            </div>
            <div class="metric-value">{value:,}</div>
            <div class="metric-note">{note}</div>
        </div>
    """


def donut_svg(shortlisted: int, manual: int, rejected: int) -> str:
    """Render candidate decision circular donut SVG."""
    total = shortlisted + manual + rejected
    ring = "<circle cx='18' cy='18' r='15.9155' fill='none' stroke='#eef2f7' stroke-width='3.2'/>"
    if total == 0:
        return ring
    segments, offset = "", 0.0
    for val, color in ((shortlisted, "#2563eb"), (manual, "#f59e0b"), (rejected, "#ef4444")):
        if val <= 0:
            continue
        pct = val / total * 100
        segments += (
            f"<circle cx='18' cy='18' r='15.9155' fill='none' stroke='{color}' stroke-width='3.2' "
            f"stroke-dasharray='{pct:.2f} {100 - pct:.2f}' stroke-dashoffset='{-offset:.2f}'/>"
        )
        offset += pct
    return ring + segments


def status_badge(status: str) -> str:
    """Render colored pill badge for candidate screening status."""
    s = status or "Pending"
    cls = "b-ok" if s == "Shortlisted" else ("b-no" if s == "Rejected" else "b-mid")
    return f"<span class='badge {cls}'>{_html.escape(s)}</span>"
