from typing import Optional
from fastapi import Header, HTTPException, status
from app.config import settings


def verify_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")):
    """
    Enforce X-API-Key header verification on mutation endpoints if API_KEY is configured.
    If API_KEY is unset (default development mode), access is permitted seamlessly.
    """
    configured_key = (settings.API_KEY or "").strip()
    if not configured_key:
        return True

    if not x_api_key or x_api_key.strip() != configured_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )
    return True
