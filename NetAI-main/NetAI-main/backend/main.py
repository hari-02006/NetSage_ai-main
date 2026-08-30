import json
import logging

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

from config import CORS_ORIGINS
from routes import assistant, auth, cases, dashboard, intake

logger = logging.getLogger("netsage")

app = FastAPI(title="NetSage AI", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

_DETAIL_500 = {"detail": "Something went wrong on the server. Please try again."}


class SecurityHeadersMiddleware:
    """Security headers on every response. Plain ASGI, not BaseHTTPMiddleware.

    Also the last line for CORS-safety: an escaping exception would otherwise
    reach Starlette's ServerErrorMiddleware, which answers with a bare 500 that
    carries no CORS/security headers and surfaces in browsers as a bogus "CORS
    blocked" error. We catch it here and emit the JSON 500 with headers."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Content-Security-Policy"] = "default-src 'none'"
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception:  # noqa: BLE001 — guarantee a compliant 500, never a bare one
            logger.exception("Unhandled error on %s %s",
                             scope.get("method"), scope.get("path"))
            headers = [
                (b"content-type", b"application/json"),
                (b"content-security-policy", b"default-src 'none'"),
                (b"x-content-type-options", b"nosniff"),
                (b"x-frame-options", b"DENY"),
                (b"referrer-policy", b"no-referrer"),
                (b"content-length", str(len(json.dumps(_DETAIL_500).encode())).encode()),
            ]
            origin = MutableHeaders(scope=scope).get("origin")
            if origin in CORS_ORIGINS:
                headers.insert(2, (b"access-control-allow-origin", origin.encode()))
                headers.insert(3, (b"vary", b"Origin"))
            body = json.dumps(_DETAIL_500).encode()
            await send({"type": "http.response.start", "status": 500, "headers": headers})
            await send({"type": "http.response.body", "body": body})


app.add_middleware(SecurityHeadersMiddleware)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    # Generic 500: diagnose.py already degrades LLM failures to the mock; this
    # keeps provider/DB exception text and tracebacks off the wire for anything
    # that still escapes.
    logger.error("Unhandled on %s %s: %s", request.method, request.url.path, exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server. Please try again."})


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(intake.router)
app.include_router(cases.router)
app.include_router(dashboard.router)
app.include_router(assistant.router)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)