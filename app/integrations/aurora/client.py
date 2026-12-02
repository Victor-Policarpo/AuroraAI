import os
import httpx


class AuroraIntegrationError(Exception):
    pass


def is_mock_enabled() -> bool:
    return os.getenv("AURORA_USE_MOCK", "false").lower() == "true"

def get_aurora_http_client() -> httpx.AsyncClient:
    base_url = (os.getenv("AURORA_API_BASE_URL"))
    internal_key = (os.getenv("AURORA_INTERNAL_API_KEY") or "").strip()

    headers = {"Accept": "application/json"}
    if internal_key:
        headers["X-Internal-Api-Key"] = internal_key
    if not base_url:
        raise ValueError("AURORA_API_BASE_URL environment variable is not set.")

    return httpx.AsyncClient(
        base_url=base_url,
        headers=headers,
        timeout=httpx.Timeout(10.0, connect=5.0),
    )