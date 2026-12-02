import os
import secrets
from fastapi import Header, HTTPException, status

def require_admin_api_key(
    x_admin_api_key: str | None = Header(default=None, alias="X-Admin-Api-Key"),
) -> None:
    expected_key = (os.getenv("ADMIN_API_KEY") or "").strip()

    if not expected_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="ADMIN_API_KEY is not configured on the server.",
        )

    if not x_admin_api_key or not secrets.compare_digest(x_admin_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Invalid or missing X-Admin-Api-Key header.",
        )

def require_internal_api_key(
x_internal_api_key: str | None = Header(default=None, alias="X-Internal-Api-Key"),
) -> None:
    expected_key = (os.getenv("AURORA_INTERNAL_API_KEY") or "").strip()

    if not expected_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AURORA_INTERNAL_API_KEY is not configured on the server.",
        )

    if not x_internal_api_key or not secrets.compare_digest(x_internal_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Invalid or missing X-Internal-Api-Key header.",
        )