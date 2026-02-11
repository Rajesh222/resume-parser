"""Pydantic models for request/response validation in the Resume Parser API."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Extracted resume sub-models ──────────────────────────────────────────────


class ContactInfo(BaseModel):
    """Contact details extracted from a resume."""

    name: Optional[str] = Field(None, description="Full name of the candidate")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="City / State / Country")
    linkedin: Optional[str] = Field(None, description="LinkedIn profile URL")
    github: Optional[str] = Field(None, description="GitHub profile URL")
    portfolio: Optional[str] = Field(None, description="Portfolio / personal website URL")


class WorkExperience(BaseModel):
    """A single work-experience entry."""

    company: Optional[str] = Field(None, description="Employer / company name")
    role: Optional[str] = Field(None, description="Job title or role")
    duration: Optional[str] = Field(None, description="Employment period (e.g. Jan 2020 - Mar 2022)")
    responsibilities: list[str] = Field(
        default_factory=list,
        description="Key responsibilities and achievements",
    )


class Education(BaseModel):
    """A single education entry."""

    degree: Optional[str] = Field(None, description="Degree obtained (e.g. B.Sc. Computer Science)")
    institution: Optional[str] = Field(None, description="University or institution name")
    year: Optional[str] = Field(None, description="Graduation year or date range")
    gpa: Optional[str] = Field(None, description="GPA or percentage, if mentioned")


class Certification(BaseModel):
    """A single certification entry."""

    name: Optional[str] = Field(None, description="Name of the certification")
    issuer: Optional[str] = Field(None, description="Issuing organisation")
    year: Optional[str] = Field(None, description="Year obtained")


class Project(BaseModel):
    """A single project entry."""

    name: Optional[str] = Field(None, description="Project name")
    description: Optional[str] = Field(None, description="Brief description")
    technologies: list[str] = Field(default_factory=list, description="Technologies used")


# ── Top-level extracted data ─────────────────────────────────────────────────


class ResumeData(BaseModel):
    """Complete structured data extracted from a resume."""

    contact: ContactInfo = Field(default_factory=ContactInfo)
    professional_summary: Optional[str] = Field(None, description="Professional summary or objective")
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list, description="Technical and soft skills")
    certifications: list[Certification] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list, description="Spoken / written languages")


# ── API response models ──────────────────────────────────────────────────────


class ResumeResponse(BaseModel):
    """Response returned after successful resume parsing."""

    document_id: str = Field(..., description="Unique identifier for the parsed document")
    filename: str = Field(..., description="Original uploaded filename")
    parsed_at: datetime = Field(default_factory=datetime.utcnow, description="Timestamp of parsing")
    data: ResumeData


class ErrorResponse(BaseModel):
    """Standard error response body."""

    detail: str = Field(..., description="Human-readable error message")


class HealthResponse(BaseModel):
    """Health-check response."""

    status: str = "ok"
    version: str = "1.0.0"
