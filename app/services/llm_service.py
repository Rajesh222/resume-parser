"""LLM integration service for resume text extraction.

Supports groq backends.  The active provider is
selected via the ``LLM_PROVIDER`` environment variable.
"""

from __future__ import annotations

import json
from typing import Any

from app.config import settings
from app.utils.logger import logger

# ── System prompt shared by all providers ────────────────────────────────────

SYSTEM_PROMPT = """You are an expert resume parser. Given the raw text of a resume, extract structured information and return it as valid JSON.

Return ONLY a JSON object with the following structure (no markdown, no explanation, just pure JSON):
{
  "contact": {
    "name": "Full Name",
    "email": "email@example.com",
    "phone": "+1-234-567-8900",
    "location": "City, State, Country",
    "linkedin": "linkedin.com/in/profile",
    "github": "github.com/username",
    "portfolio": "https://portfolio.example.com"
  },
  "professional_summary": "A brief professional summary or objective statement.",
  "work_experience": [
    {
      "company": "Company Name",
      "role": "Job Title",
      "duration": "Start Date - End Date",
      "responsibilities": ["Responsibility 1", "Responsibility 2"]
    }
  ],
  "education": [
    {
      "degree": "Degree Name",
      "institution": "University Name",
      "year": "Graduation Year or Date Range",
      "gpa": "GPA or percentage if mentioned"
    }
  ],
  "skills": ["Skill 1", "Skill 2", "Skill 3"],
  "certifications": [
    {
      "name": "Certification Name",
      "issuer": "Issuing Organization",
      "year": "Year"
    }
  ],
  "projects": [
    {
      "name": "Project Name",
      "description": "Brief description of the project",
      "technologies": ["Tech 1", "Tech 2"]
    }
  ],
  "languages": ["English", "Spanish"]
}

Rules:
- Extract as much information as possible from the resume text.
- If a field is not found in the resume, use null for single values or an empty list for arrays.
- Do NOT invent or hallucinate information — only extract what is present.
- Separate technical skills and soft skills into a single flat list.
- For work experience, extract each position separately even within the same company.
- Return ONLY the JSON object, no surrounding text or markdown fences.
"""


def _clean_json_response(text: str) -> str:
    """Strip markdown fences and leading/trailing whitespace from LLM output."""
    text = text.strip()
    if text.startswith("```"):
        # Remove ```json ... ``` wrapper
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()


# ── Provider implementations ────────────────────────────────────────────────


async def _call_groq(resume_text: str) -> dict[str, Any]:
    """Call the Groq API (OpenAI-compatible)."""
    from openai import AsyncOpenAI

    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not set. Please configure it in the .env file.")

    client = AsyncOpenAI(
        api_key=settings.GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )
    logger.info("Calling Groq model: {}", settings.GROQ_MODEL)

    response = await client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Parse the following resume text:\n\n{resume_text}"},
        ],
        temperature=0.1,
        max_tokens=4096,
    )

    raw = response.choices[0].message.content or ""
    return json.loads(_clean_json_response(raw))


# ── Public interface ─────────────────────────────────────────────────────────

_PROVIDERS = {
    "groq": _call_groq,
}


async def extract_resume_data(resume_text: str) -> dict[str, Any]:
    """Send resume text to the configured LLM and return structured data.

    Args:
        resume_text: Raw text content extracted from the resume file.

    Returns:
        A dictionary matching the ``ResumeData`` schema.

    Raises:
        ValueError: If the LLM provider is unknown or not configured.
        json.JSONDecodeError: If the LLM response cannot be parsed.
    """
    provider = settings.LLM_PROVIDER.lower()
    handler = _PROVIDERS.get(provider)

    if handler is None:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{provider}'. "
            f"Choose from: {', '.join(_PROVIDERS.keys())}"
        )

    logger.info("Using LLM provider: {}", provider)
    return await handler(resume_text)
