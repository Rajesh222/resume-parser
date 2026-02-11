"""Resume file parsing service.

Handles text extraction from PDF and DOCX files, invokes the LLM service,
and persists results in an in-memory store.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from app.models import ResumeData, ResumeResponse
from app.services.llm_service import extract_resume_data
from app.utils.logger import logger

# ── In-memory document store (swap for a DB in production) ───────────────────

_document_store: dict[str, dict[str, Any]] = {}


# ── Text extraction helpers ──────────────────────────────────────────────────


def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text from a PDF using PyMuPDF (fitz).

    Args:
        file_path: Path to the PDF file.

    Returns:
        Concatenated text from all pages.

    Raises:
        RuntimeError: If text extraction fails.
    """
    import fitz  # PyMuPDF

    try:
        text_parts: list[str] = []
        with fitz.open(str(file_path)) as doc:
            for page_num, page in enumerate(doc, start=1):
                page_text = page.get_text()
                if page_text:
                    text_parts.append(page_text)
                logger.debug("Extracted text from PDF page {}", page_num)

        full_text = "\n".join(text_parts)
        if not full_text.strip():
            raise RuntimeError("PDF appears to contain no extractable text (might be image-based).")
        logger.info("Extracted {} characters from PDF '{}'", len(full_text), file_path.name)
        return full_text
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Failed to extract text from PDF: {exc}") from exc


def extract_text_from_docx(file_path: Path) -> str:
    """Extract text from a DOCX file using python-docx.

    Args:
        file_path: Path to the DOCX file.

    Returns:
        Concatenated paragraph text.

    Raises:
        RuntimeError: If text extraction fails.
    """
    from docx import Document

    try:
        doc = Document(str(file_path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        full_text = "\n".join(paragraphs)

        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    full_text += "\n" + row_text

        if not full_text.strip():
            raise RuntimeError("DOCX appears to contain no extractable text.")
        logger.info("Extracted {} characters from DOCX '{}'", len(full_text), file_path.name)
        return full_text
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Failed to extract text from DOCX: {exc}") from exc


def extract_text(file_path: Path) -> str:
    """Route to the correct extractor based on file extension.

    Args:
        file_path: Path to a resume file (PDF or DOCX).

    Returns:
        Plain-text content of the resume.

    Raises:
        ValueError: If the file extension is unsupported.
    """
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(file_path)
    elif suffix == ".docx":
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: '{suffix}'. Only PDF and DOCX are accepted.")


# ── Core parsing pipeline ───────────────────────────────────────────────────


async def parse_resume(file_path: Path, filename: str) -> ResumeResponse:
    """Full parsing pipeline: extract text → call LLM → store & return result.

    Args:
        file_path: Path to the saved upload.
        filename: Original filename from the client.

    Returns:
        A ``ResumeResponse`` with the extracted data and a document ID.
    """
    logger.info("Starting resume parsing for '{}'", filename)

    # 1. Extract raw text
    raw_text = extract_text(file_path)
    logger.debug("Raw text length: {} characters", len(raw_text))

    # 2. Send to LLM for structured extraction
    extracted: dict[str, Any] = await extract_resume_data(raw_text)
    logger.info("LLM extraction complete for '{}'", filename)

    # 3. Validate through Pydantic
    resume_data = ResumeData.model_validate(extracted)

    # 4. Build response
    document_id = str(uuid.uuid4())
    response = ResumeResponse(
        document_id=document_id,
        filename=filename,
        parsed_at=datetime.utcnow(),
        data=resume_data,
    )

    # 5. Persist in memory
    _document_store[document_id] = response.model_dump(mode="json")
    logger.info("Stored parsed resume with document_id={}", document_id)

    return response


# ── Retrieval ────────────────────────────────────────────────────────────────


def get_resume(document_id: str) -> dict[str, Any] | None:
    """Retrieve a previously parsed resume by its document ID.

    Args:
        document_id: UUID string assigned during parsing.

    Returns:
        The stored resume dict, or ``None`` if not found.
    """
    return _document_store.get(document_id)
