"""Movie Night - FastAPI entry point."""
import logging
import re
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.core.config import get_settings
from app.core.database import get_engine, get_session
from app.routers import admin_settings, auth, backup, email, invites, movies, notifications, picker, ratings, reviews, skips, users
from app.services.runtime_settings import get_effective_branding, get_effective_smtp, load_runtime_settings
from app.services.secrets import init_app_secrets

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        with Session(get_engine()) as session:
            init_app_secrets(session)
            load_runtime_settings(session)
    except Exception as exc:
        logger.warning("Could not initialize persisted app secrets on startup: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
    openapi_url="/api/openapi.json" if settings.debug else None,
)

# Simple in-memory rate limiter for auth & invite validation endpoints
# (matches previous nginx limit_req: ~10 req/min + burst 10 = max 20 per 60s window)
_RATE_LIMIT_PATTERN = re.compile(r"^/api/(auth/(login|register|setup|reset-password|forgot-password)|invites/validate/)")
_RATE_LIMIT_MAX_REQUESTS = 20
_RATE_LIMIT_WINDOW_SECONDS = 60.0
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_limit_lock = Lock()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    if _RATE_LIMIT_PATTERN.match(request.url.path):
        ip = _client_ip(request)
        now = time.monotonic()
        with _rate_limit_lock:
            bucket = _rate_limit_buckets[ip]
            cutoff = now - _RATE_LIMIT_WINDOW_SECONDS
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= _RATE_LIMIT_MAX_REQUESTS:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again shortly."},
                )
            bucket.append(now)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


API_PREFIX = "/api"
app.include_router(admin_settings.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(backup.router, prefix=API_PREFIX)
app.include_router(email.router, prefix=API_PREFIX)
app.include_router(invites.router, prefix=API_PREFIX)
app.include_router(movies.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)
app.include_router(picker.router, prefix=API_PREFIX)
app.include_router(ratings.router, prefix=API_PREFIX)
app.include_router(reviews.router, prefix=API_PREFIX)
app.include_router(skips.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


@app.get("/api/config", tags=["Config"])
def get_public_config(session: Session = Depends(get_session)):
    return {
        **get_effective_branding(session),
        "email_enabled": get_effective_smtp(session).configured,
    }


# Serve built Vue frontend (present inside the consolidated Docker image)
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if _STATIC_DIR.is_dir():
    _assets_dir = _STATIC_DIR / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")

    _static_root = _STATIC_DIR.resolve()
    _index_file = _static_root / "index.html"
    _no_cache_files = {"index.html", "sw.js", "manifest.json"}
    _no_cache_headers = {"Cache-Control": "no-cache, no-store, must-revalidate"}

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (_static_root / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(_static_root):
            if candidate.name in _no_cache_files:
                return FileResponse(candidate, headers=_no_cache_headers)
            return FileResponse(candidate)
        return FileResponse(_index_file, headers=_no_cache_headers)
