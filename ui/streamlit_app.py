"""Streamlit UI for the Resume Parser application.

Provides a clean web interface to upload resumes, trigger parsing,
and display the structured results in organised sections.
"""

from __future__ import annotations

import requests
import streamlit as st

# ── Page configuration ──────────────────────────────────────────────────────

st.set_page_config(
    page_title="Resume Parser",
    page_icon="📄",
    layout="wide",
)

API_BASE_URL = "http://127.0.0.1:8000"

# ── Custom CSS ───────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #2c3e50;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.3rem;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
    }
    .info-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        border-left: 4px solid #1f77b4;
    }
    .skill-tag {
        display: inline-block;
        background-color: #e3f2fd;
        color: #1565c0;
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        margin: 0.2rem;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Helper functions ─────────────────────────────────────────────────────────


def upload_resume(file) -> dict | None:
    """Send the file to the FastAPI backend and return the JSON response."""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        response = requests.post(f"{API_BASE_URL}/api/upload", files=files, timeout=120)
        if response.status_code == 201:
            return response.json()
        else:
            error_detail = response.json().get("detail", "Unknown error")
            st.error(f"❌ Error ({response.status_code}): {error_detail}")
            return None
    except requests.ConnectionError:
        st.error("❌ Cannot connect to the API server. Make sure the FastAPI backend is running on port 8000.")
        return None
    except requests.Timeout:
        st.error("❌ Request timed out. The server may be overloaded or the resume is too complex.")
        return None
    except Exception as exc:
        st.error(f"❌ Unexpected error: {exc}")
        return None


def fetch_resume(document_id: str) -> dict | None:
    """Retrieve a previously parsed resume by its document ID."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/resume/{document_id}", timeout=30)
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            st.warning("⚠️ No resume found with that Document ID.")
            return None
        else:
            st.error(f"❌ Error ({response.status_code}): {response.json().get('detail', 'Unknown error')}")
            return None
    except requests.ConnectionError:
        st.error("❌ Cannot connect to the API server.")
        return None
    except Exception as exc:
        st.error(f"❌ Unexpected error: {exc}")
        return None


def render_contact(contact: dict) -> None:
    """Render the contact information card."""
    st.markdown('<div class="section-header">📋 Contact Information</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    fields = [
        ("👤 Name", contact.get("name")),
        ("📧 Email", contact.get("email")),
        ("📱 Phone", contact.get("phone")),
        ("📍 Location", contact.get("location")),
        ("🔗 LinkedIn", contact.get("linkedin")),
        ("💻 GitHub", contact.get("github")),
        ("🌐 Portfolio", contact.get("portfolio")),
    ]
    for i, (label, value) in enumerate(fields):
        if value:
            cols[i % 2].markdown(f"**{label}:** {value}")


def render_summary(summary: str | None) -> None:
    """Render the professional summary section."""
    if summary:
        st.markdown('<div class="section-header">📝 Professional Summary</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="info-card">{summary}</div>', unsafe_allow_html=True)


def render_work_experience(experiences: list[dict]) -> None:
    """Render work experience entries."""
    if not experiences:
        return
    st.markdown('<div class="section-header">💼 Work Experience</div>', unsafe_allow_html=True)
    for exp in experiences:
        with st.expander(f"**{exp.get('role', 'Role N/A')}** at {exp.get('company', 'Company N/A')}", expanded=True):
            if exp.get("duration"):
                st.markdown(f"🗓️ *{exp['duration']}*")
            responsibilities = exp.get("responsibilities", [])
            if responsibilities:
                for resp in responsibilities:
                    st.markdown(f"• {resp}")


def render_education(education_list: list[dict]) -> None:
    """Render education entries."""
    if not education_list:
        return
    st.markdown('<div class="section-header">🎓 Education</div>', unsafe_allow_html=True)
    for edu in education_list:
        col1, col2 = st.columns([3, 1])
        with col1:
            degree = edu.get("degree", "Degree N/A")
            institution = edu.get("institution", "Institution N/A")
            st.markdown(f"**{degree}**")
            st.markdown(f"*{institution}*")
            if edu.get("gpa"):
                st.markdown(f"GPA: {edu['gpa']}")
        with col2:
            if edu.get("year"):
                st.markdown(f"📅 {edu['year']}")
        st.divider()


def render_skills(skills: list[str]) -> None:
    """Render skills as coloured tags."""
    if not skills:
        return
    st.markdown('<div class="section-header">🛠️ Skills</div>', unsafe_allow_html=True)
    tags_html = " ".join(f'<span class="skill-tag">{skill}</span>' for skill in skills)
    st.markdown(tags_html, unsafe_allow_html=True)


def render_certifications(certs: list[dict]) -> None:
    """Render certification entries."""
    if not certs:
        return
    st.markdown('<div class="section-header">🏆 Certifications</div>', unsafe_allow_html=True)
    for cert in certs:
        name = cert.get("name", "N/A")
        issuer = cert.get("issuer", "")
        year = cert.get("year", "")
        line = f"**{name}**"
        if issuer:
            line += f" — {issuer}"
        if year:
            line += f" ({year})"
        st.markdown(f"• {line}")


def render_projects(projects: list[dict]) -> None:
    """Render project entries."""
    if not projects:
        return
    st.markdown('<div class="section-header">🚀 Projects</div>', unsafe_allow_html=True)
    for proj in projects:
        with st.expander(f"**{proj.get('name', 'Unnamed Project')}**", expanded=False):
            if proj.get("description"):
                st.markdown(proj["description"])
            techs = proj.get("technologies", [])
            if techs:
                st.markdown("**Technologies:** " + ", ".join(techs))


def render_languages(languages: list[str]) -> None:
    """Render spoken/written languages."""
    if not languages:
        return
    st.markdown('<div class="section-header">🌍 Languages</div>', unsafe_allow_html=True)
    st.markdown(", ".join(languages))


def display_results(data: dict) -> None:
    """Render all extracted resume data."""
    resume = data.get("data", {})

    # Metadata bar
    col1, col2 = st.columns(2)
    col1.metric("Document ID", data.get("document_id", "N/A"))
    col2.metric("Parsed At", data.get("parsed_at", "N/A")[:19].replace("T", " "))

    st.divider()

    render_contact(resume.get("contact", {}))
    render_summary(resume.get("professional_summary"))
    render_work_experience(resume.get("work_experience", []))
    render_education(resume.get("education", []))
    render_skills(resume.get("skills", []))
    render_certifications(resume.get("certifications", []))
    render_projects(resume.get("projects", []))
    render_languages(resume.get("languages", []))


# ── Main UI layout ──────────────────────────────────────────────────────────

st.markdown('<div class="main-header">📄 Resume Parser</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Upload a resume in PDF or DOCX format to extract structured information using AI.</div>',
    unsafe_allow_html=True,
)

tab_upload, tab_lookup = st.tabs(["📤 Upload Resume", "🔍 Look Up by ID"])

# ── Tab 1: Upload ───────────────────────────────────────────────────────────

with tab_upload:
    uploaded_file = st.file_uploader(
        "Choose a resume file",
        type=["pdf", "docx"],
        help="Supported formats: PDF, DOCX. Maximum size: 10 MB.",
    )

    if uploaded_file is not None:
        st.info(f"📎 **File:** {uploaded_file.name}  |  **Size:** {uploaded_file.size / 1024:.1f} KB")

        if st.button("🔍 Extract Information", type="primary", use_container_width=True):
            with st.spinner("Parsing resume… This may take a moment."):
                result = upload_resume(uploaded_file)
            if result:
                st.success("✅ Resume parsed successfully!")
                st.balloons()
                display_results(result)

# ── Tab 2: Look up ──────────────────────────────────────────────────────────

with tab_lookup:
    doc_id = st.text_input("Enter Document ID", placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000")
    if st.button("🔎 Retrieve Resume", use_container_width=True):
        if not doc_id.strip():
            st.warning("Please enter a Document ID.")
        else:
            with st.spinner("Fetching resume data…"):
                result = fetch_resume(doc_id.strip())
            if result:
                st.success("✅ Resume data retrieved!")
                display_results(result)
