import hmac
import os

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader


API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Security(API_KEY_HEADER)) -> None:
    expected_api_key = os.environ.get("SURGELENS_API_KEY", "dev-secret-key")
    if api_key is None or not hmac.compare_digest(api_key, expected_api_key):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
