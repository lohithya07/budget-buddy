"""Budget Buddy API entry point.

Two ways to run it:

* Development — Vite serves the React app on :5173 and proxies /api here.
* Single service (Docker / Render) — `npm run build` in frontend/ leaves the
  built app in frontend/dist, and this app serves it too, so one URL serves
  both the UI and the API.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import BACKEND_DIR, get_settings
from .database.db import init_db
from .routes import ai, analytics, budgets, categories, demo, goals, transactions

APP_VERSION = "0.7.2"

# The built React app is served from here when it exists.
FRONTEND_DIST = Path(
    os.environ.get("FRONTEND_DIST", str(BACKEND_DIR.parent / "frontend" / "dist"))
).resolve()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Budget Buddy API",
    version=APP_VERSION,
    description=(
        "Backend for Budget Buddy, an AI-powered financial awareness companion. "
        "All totals and insights are calculated in Python from stored transactions; "
        "the AI only parses natural-language input."
    ),
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Turn pydantic's error list into one readable sentence for the UI."""
    parts: list[str] = []
    for error in exc.errors():
        location = ".".join(
            str(p) for p in error.get("loc", ()) if p not in ("body", "query", "path")
        )
        message = str(error.get("msg", "Invalid value")).replace("Value error, ", "")
        parts.append(f"{location}: {message}" if location else message)
    detail = "; ".join(parts) or "Invalid request."
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get("/api/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "version": APP_VERSION,
        "frontend": "bundled" if (FRONTEND_DIST / "index.html").is_file() else "vite-dev",
        "ai": {
            "configured": settings.sarvam_configured,
            "mode": "sarvam" if settings.sarvam_configured else "local-rules",
            "chat_model": settings.sarvam_chat_model,
            "stt_model": settings.sarvam_stt_model,
            "translate_model": settings.sarvam_translate_model,
            "tts_model": settings.sarvam_tts_model,
        },
        "products": [
            {"id": "chat", "name": "Sarvam-105B", "model": settings.sarvam_chat_model, "use": "parses sentences into expenses and phrases insights"},
            {"id": "stt", "name": "Saaras", "model": settings.sarvam_stt_model, "use": "English and Telugu voice to text"},
            {"id": "translate", "name": "Mayura", "model": settings.sarvam_translate_model, "use": "Telugu interface text"},
            {"id": "tts", "name": "Bulbul", "model": settings.sarvam_tts_model, "use": "reads the weekly reflection aloud"},
        ],
    }


@app.get("/")
def root():
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"name": "Budget Buddy API", "version": APP_VERSION, "docs": "/docs"}


app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(analytics.router)
app.include_router(goals.router)
app.include_router(budgets.router)
app.include_router(ai.router)
app.include_router(demo.router)


# --------------------------------------------------------------------------- #
# Single-service mode: serve the built React app (frontend/dist)
# --------------------------------------------------------------------------- #

if (FRONTEND_DIST / "index.html").is_file():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        """Real files are served as-is; every other path gets index.html so
        client-side routes like /goals or /whatif work on a refresh."""
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found.")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and FRONTEND_DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
