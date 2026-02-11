# 📄 Resume Parser

An AI-powered resume parsing system that extracts structured information from uploaded resumes (PDF/DOCX) using Large Language Models and displays results through a REST API and web interface.

---

## ✨ Features

- **Multi-format support** — Accepts PDF and DOCX resume files
- **LLM-powered extraction** — Uses GROQ  to extract structured information
- **RESTful API** — FastAPI backend with auto-generated Swagger docs
- **Web Interface** — Clean Streamlit UI for uploading and viewing results
- **Structured output** — Extracts contact info, work experience, education, skills, certifications, projects, and languages
- **Error handling** — Meaningful HTTP status codes and user-friendly error messages
- **Structured logging** — JSON-formatted logs via Loguru

## 🏗️ Project Structure

```
resume-parser/
├── README.md
├── requirements.txt
├── .env.example            # Example environment variables
├── .env                    # Your local environment config (git-ignored)
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI application & endpoints
│   ├── models.py           # Pydantic request/response models
│   ├── config.py           # Settings from environment variables
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser.py       # Text extraction & parsing pipeline
│   │   └── llm_service.py  # LLM integration (OpenAI / Anthropic / Ollama)
│   └── utils/
│       ├── __init__.py
│       └── logger.py       # Loguru logging configuration
├── ui/
│   └── streamlit_app.py    # Streamlit web interface
└── data/
    └── uploads/            # Uploaded resume files
```

## 🚀 Quick Start

### Prerequisites

- An API key for at least one LLM provider (groq)

### 1. Clone & navigate

```bash
cd resume-parser
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file and fill in your API key:

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```env
LLM_PROVIDER=openai              # or anthropic / ollama
OPENAI_API_KEY=sk-your-key-here  # required if LLM_PROVIDER=openai
```

### 5. Start the FastAPI backend

```bash
cd resume-parser
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API docs are available at:
- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### 6. Start the Streamlit UI (in a separate terminal)

```bash
cd resume-parser
streamlit run ui/streamlit_app.py
```

The web interface opens at [http://localhost:8501](http://localhost:8501).

---

## 📡 API Endpoints

### `POST /api/upload`

Upload and parse a resume.

**Request:** `multipart/form-data` with field `file` (PDF or DOCX)

**Response (201):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "resume.pdf",
  "parsed_at": "2026-02-09T12:00:00",
  "data": {
    "contact": { "name": "John Doe", "email": "john@example.com", ... },
    "professional_summary": "...",
    "work_experience": [...],
    "education": [...],
    "skills": [...],
    "certifications": [...],
    "projects": [...],
    "languages": [...]
  }
}
```

**Error responses:** `400` (bad file), `422` (extraction failure), `500` (server error)

### `GET /api/resume/{document_id}`

Retrieve previously parsed resume data.

**Response (200):** Same structure as upload response  
**Error response:** `404` if document ID not found

### `GET /health`

Health-check endpoint.

---

## 🔌 LLM Provider Configuration

| Provider  | Env vars required                           | Notes                     |
|-----------|---------------------------------------------|---------------------------|
| OpenAI    | `LLM_PROVIDER=openai`, `OPENAI_API_KEY`    | GPT-3.5-turbo by default  |
| Anthropic | `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY` | Claude 3 Haiku by default |
| Ollama    | `LLM_PROVIDER=ollama`                      | Requires local Ollama server running |

Change the model by setting `OPENAI_MODEL`, `ANTHROPIC_MODEL`, or `OLLAMA_MODEL` in `.env`.

---

## 🧪 Testing with cURL

```bash
# Upload a resume
curl -X POST http://127.0.0.1:8000/api/upload \
  -F "file=@path/to/resume.pdf"

# Retrieve parsed data
curl http://127.0.0.1:8000/api/resume/<document_id>

# Health check
curl http://127.0.0.1:8000/health
```

---

## 🏛️ Design Decisions

- **In-memory storage** — Parsed results are stored in a Python dictionary for simplicity. In production, swap for a database (PostgreSQL, MongoDB, etc.).
- **Pydantic validation** — All API inputs/outputs are validated through Pydantic v2 models.
- **Separation of concerns** — Routes (`main.py`), data models (`models.py`), business logic (`services/`), and configuration (`config.py`) are clearly separated.
- **Structured logging** — Loguru provides colour-coded console output for development and JSON-structured file logs for production.
- **Multi-provider LLM** — The architecture supports swapping between OpenAI, Anthropic, and Ollama with a single environment variable change.

---

## 📋 Extracted Fields

| Field                  | Description                                    |
|------------------------|------------------------------------------------|
| Contact Information    | Name, email, phone, location, LinkedIn, GitHub |
| Professional Summary   | Objective or summary statement                 |
| Work Experience        | Company, role, duration, responsibilities      |
| Education              | Degree, institution, year, GPA                 |
| Skills                 | Technical and soft skills (flat list)           |
| Certifications         | Name, issuer, year                             |
| Projects               | Name, description, technologies                |
| Languages              | Spoken/written languages                       |
