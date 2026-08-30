import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


SUPABASE_URL = _get("SUPABASE_URL")
SUPABASE_SERVICE_KEY = _get("SUPABASE_SERVICE_KEY")
LLM_API_KEY = _get("LLM_API_KEY")
LLM_MODEL = _get("LLM_MODEL", "gemini-3-flash-preview")
BACKEND_USER_ID = _get("BACKEND_USER_ID")
TOKEN_SECRET = _get("TOKEN_SECRET", "netsage-dev-secret")
CORS_ORIGINS = [o for o in _get("BACKEND_CORS_ORIGINS", "http://localhost:3000").split(",") if o]

# True when real Supabase + real LLM are configured; otherwise local fallbacks.
REAL_SUPABASE = bool(SUPABASE_URL and SUPABASE_SERVICE_KEY)
REAL_LLM = bool(LLM_API_KEY)

# Production startup gate: fail fast with a clear message instead of trying to
# run against local fallbacks or erroring on the first request. NETSAGE_ENV is
# "development" by default so unkeyed local runs still work.
ENV = _get("NETSAGE_ENV", "development").lower()
if ENV == "production":
    _missing = [
        name
        for name, val in (
            ("SUPABASE_URL", SUPABASE_URL),
            ("SUPABASE_SERVICE_KEY", SUPABASE_SERVICE_KEY),
            ("LLM_API_KEY", LLM_API_KEY),
            ("BACKEND_CORS_ORIGINS", ",".join(CORS_ORIGINS)),
        )
        if not val
    ]
    if TOKEN_SECRET == "netsage-dev-secret":
        _missing.append("TOKEN_SECRET (dev default is not allowed in production)")
    if _missing:
        raise RuntimeError(
            "NetSage AI backend refuses to start: missing required env vars "
            f"for production: {', '.join(sorted(_missing))}. Set NETSAGE_ENV "
            "back to 'development' only for local unkeyed testing."
        )