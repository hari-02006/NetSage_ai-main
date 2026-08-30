"""Auth: login / signup / me. Emits a short-lived HMAC-signed session token.

- Real Supabase: credentials go to Supabase Auth (users live in auth.users).
- Local mode: users table in SQLite; a seeded reviewer account is created on
  first import so a one-day demo has self-serve review access.
The token is verified by callers who choose to require a session.
"""
import hashlib
import hmac
import logging
import secrets
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from config import REAL_SUPABASE, SUPABASE_SERVICE_KEY, SUPABASE_URL, TOKEN_SECRET
from db import repo
from db.supabase_client import sb

logger = logging.getLogger("netsage")

router = APIRouter(prefix="/api/auth", tags=["auth"])

SEED_REVIEWER = {"email": "reviewer@netsage.local", "password": "DemoPass123", "name": "Reviewer"}
TTL_SECONDS = 7 * 24 * 3600

_PBKDF2_ITER = 100_000


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _PBKDF2_ITER)
    return f"{salt}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$")
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _PBKDF2_ITER)
        return hmac.compare_digest(check.hex(), digest)
    except ValueError:
        return False


def _sign(user_id: str) -> str:
    exp = str(int(time.time()) + TTL_SECONDS)
    payload = f"{user_id}.{exp}"
    sig = hmac.new(TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def require_user(authorization: str | None = Header(default=None)) -> dict:
    """Dependency: returns a valid session's user dict, else 401."""
    token = (authorization or "").removeprefix("Bearer ").strip()
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Missing or malformed session token")
    user_id, exp, sig = parts
    if not hmac.compare_digest(
        hmac.new(TOKEN_SECRET.encode(), f"{user_id}.{exp}".encode(), hashlib.sha256).hexdigest(), sig
    ) or int(exp) < time.time():
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return {"id": user_id}


def _seed_local_reviewer() -> None:
    if repo.local_user_by_email(SEED_REVIEWER["email"]):
        return
    repo.local_upsert_user(SEED_REVIEWER["email"], SEED_REVIEWER["name"],
                           _hash_password(SEED_REVIEWER["password"]))


def _session(user_id: str, email: str, name: str) -> dict:
    return {"token": _sign(user_id), "user": {"id": user_id, "email": email, "name": name}}


class CredentialsIn(BaseModel):
    email: str
    password: str
    name: str | None = None


@router.post("/signup")
def signup(body: CredentialsIn):
    email, password = body.email.strip().lower(), body.password
    if not email or len(password) < 8:
        raise HTTPException(status_code=400, detail="Email required and password must be at least 8 characters")
    if REAL_SUPABASE:
        try:
            profile = sb.auth.admin.create_user({"email": email, "password": password,
                                                 "email_confirm": True,  # lab/demo: no confirmation link flow
                                                 "user_metadata": {"name": body.name or email.split("@")[0]}})
            uid = profile.user.id
        except Exception as e:  # noqa: BLE001 — classify common cause, log the rest
            logger.error("Signup failed for %s: %s", email, e)
            if "already" in str(e).lower() or "exists" in str(e).lower():
                raise HTTPException(status_code=400, detail="An account with that email already exists — try signing in.") from e
            raise HTTPException(status_code=400, detail="Signup failed — please try again later.") from e
    else:
        if repo.local_user_by_email(email):
            raise HTTPException(status_code=400, detail="An account with that email already exists")
        repo.local_upsert_user(email, body.name or email.split("@")[0], _hash_password(password))
        uid = repo.local_user_by_email(email)["id"]
    return _session(uid, email, body.name or email.split("@")[0])


@router.post("/login")
def login(body: CredentialsIn):
    email = body.email.strip().lower()
    if REAL_SUPABASE:
        try:
            # Throwaway client: sign_in pins the user JWT on the client, which
            # would break the shared service-key data client (RLS 42501).
            from supabase import create_client
            res = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY).auth.sign_in_with_password(
                {"email": email, "password": body.password})
            u = res.user
            uid, uname = u.id, (u.user_metadata or {}).get("name") or email.split("@")[0]
        except Exception as e:  # noqa: BLE001 — never leak the provider message
            raise HTTPException(status_code=401, detail="Invalid email or password") from e
    else:
        row = repo.local_user_by_email(email)
        if not row or not _verify_password(body.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        uid, uname = row["id"], row.get("name") or email.split("@")[0]
    return _session(uid, email, uname)


@router.get("/me")
def me(user: dict = Depends(require_user)):
    return user


@router.get("/me/profile")
def my_profile(user: dict = Depends(require_user)):
    """Signed-in user's profile + their case history (all rows are theirs)."""
    cases = repo.list_cases(user_id=user["id"])
    by_status: dict[str, int] = {}
    for c in cases:
        status = c.get("status") or "draft"
        by_status[status] = by_status.get(status, 0) + 1
    return {
        "total_cases": len(cases),
        "by_status": by_status,
        "recent_cases": cases[:6],
    }


# Seed the local reviewer account on import (local mode only).
if not REAL_SUPABASE:
    _seed_local_reviewer()