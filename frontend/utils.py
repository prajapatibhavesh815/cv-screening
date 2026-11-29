from urllib.parse import quote
import streamlit as st

try:
    from frontend.config import SVG
except ImportError:
    try:
        from config import SVG
    except ImportError:
        SVG = {}


def icon_uri(inner: str, color: str) -> str:
    """Generate SVG data URI for use in CSS background-image."""
    raw = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' "
        f"stroke='{color}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{inner}</svg>"
    )
    return "data:image/svg+xml," + quote(raw)


def svg(name: str, color: str = "currentColor", size: int = 16) -> str:
    """Generate inline SVG markup for a given predefined icon name."""
    path = SVG.get(name, "")
    return (
        f"<svg width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' stroke='{color}' "
        f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{path}</svg>"
    )


def html(markup: str):
    """Render HTML safely through st.markdown (strips indentation so Markdown never treats it as code)."""
    flat = "".join(line.strip() for line in markup.strip().splitlines())
    st.markdown(flat, unsafe_allow_html=True)
