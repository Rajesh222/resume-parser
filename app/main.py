"""FastAPI application – Resume Parser REST API.

Endpoints
---------
POST /api/upload       – Upload and parse a resume (PDF / DOCX).
GET  /api/resume/{id}  – Retrieve a previously parsed resume.
GET  /health           – Health-check.
"""

from __future__ import annotations

from pathlib import Path

import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models import ErrorResponse, HealthResponse, ResumeResponse
from app.services.parser import get_resume, parse_resume
from app.utils.logger import logger

# ── App initialisation ──────────────────────────────────────────────────────

app = FastAPI(
    title="Resume Parser API",
    description="Upload resumes in PDF or DOCX format and extract structured information using LLMs.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow the Streamlit frontend (and any local dev tools) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Startup event ────────────────────────────────────────────────────────────


@app.on_event("startup")
async def _startup() -> None:
    """Ensure the upload directory exists on startup."""
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directory ready at {}", settings.UPLOAD_DIR)
    logger.info("LLM provider configured: {}", settings.LLM_PROVIDER)


# ── Endpoints ────────────────────────────────────────────────────────────────


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Return a simple health-check payload."""
    return HealthResponse()


@app.post(
    "/api/upload",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type or empty file"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal processing error"},
    },
    tags=["Resume"],
    summary="Upload and parse a resume",
)
async def upload_resume(file: UploadFile = File(..., description="Resume file (PDF or DOCX)")) -> ResumeResponse:
    """Accept a PDF or DOCX resume, extract structured data via LLM, and return the result."""

    # ── Validate filename & extension ────────────────────────────────────
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file has no filename.",
        )

    extension = Path(file.filename).suffix.lower()
    if extension not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{extension}'. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}",
        )

    # ── Validate file size ───────────────────────────────────────────────
    contents = await file.read()
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB} MB.",
        )
    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    # ── Save to disk ─────────────────────────────────────────────────────
    save_path = settings.UPLOAD_DIR / file.filename
    try:
        with open(save_path, "wb") as f:
            f.write(contents)
        logger.info("Saved uploaded file to {}", save_path)
    except OSError as exc:
        logger.error("Failed to save file: {}", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file.",
        )

    # ── Parse ────────────────────────────────────────────────────────────
    try:
        result = await parse_resume(file_path=save_path, filename=file.filename)
        return result
    except ValueError as exc:
        logger.warning("Validation / config error during parsing: {}", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        logger.error("Runtime error during parsing: {}", exc)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during resume parsing")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred while processing the resume: {exc}",
        )


@app.get(
    "/api/resume/{document_id}",
    response_model=ResumeResponse,
    responses={404: {"model": ErrorResponse, "description": "Resume not found"}},
    tags=["Resume"],
    summary="Retrieve a parsed resume",
)
async def get_resume_by_id(document_id: str) -> ResumeResponse:
    """Retrieve previously extracted resume data by its document ID."""
    data = get_resume(document_id)
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No resume found with document_id '{document_id}'.",
        )
    return ResumeResponse.model_validate(data)


# ── Entrypoint ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
    )
