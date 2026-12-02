# TalentPulse AI — Automated Resume Parser & Candidate Screening System

An industry-grade Python full-stack web application built with **Flask**, **spaCy**, **PDFPlumber**, **Scikit-Learn**, and **PostgreSQL** to help HR managers and technical recruiters automatically extract structured candidate profiles from resumes (`.pdf`, `.docx`, `.doc`, `.txt`), analyze skills, benchmark applicants against job requisitions, and shortlist top talent.

---

## Key Features

- **Multi-Format Document Text Extraction (`nlp/text_extractor.py`)**
  - Layout-aware PDF parsing with `pdfplumber` (including table-stream fallback).
  - Header, paragraph, and multi-column table parsing for `.docx` via `python-docx`.
  - Best-effort `.doc` and `.txt` extraction with text normalization.
- **spaCy NLP Entity & Skill Extraction (`nlp/resume_parser.py`, `nlp/skill_taxonomy.py`)**
  - Extracts full name (`PERSON` NER + header heuristics), email, international/US phone numbers, location (`GPE` NER + pattern matching), LinkedIn, GitHub, and portfolio URLs.
  - Normalizes and categorizes 100+ technical and leadership skills across 7 taxonomy domains using spaCy `PhraseMatcher` and alias resolution (e.g., `postgres` → `PostgreSQL`, `sklearn` → `Scikit-Learn`, `k8s` → `Kubernetes`).
  - Merges overlapping employment date intervals to accurately compute total years of experience, extracts education tiers/institutions, certifications, and projects, and computes a parser confidence score.
- **Multi-Factor AI Screening & Ranking Engine (`nlp/matcher.py`)**
  - Evaluates candidates against any job requisition using a weighted rubric:
    - **Required Skills Coverage:** 45%
    - **Preferred Skills Bonus:** 15%
    - **TF-IDF Semantic JD Similarity:** 20%
    - **Experience Alignment:** 12%
    - **Education Tier Alignment:** 8%
  - Generates matched/missing skill gap badges, AI fit verdicts (`Strong Fit`, `Good Fit`, `Partial Fit`, `Low Fit`), automated shortlisting recommendations, and human-readable explanations.
- **Searchable PostgreSQL Database & Recruiter UI**
  - Relational schema (`database/schema.sql`) with `JSONB` columns, `GIN` skill indexes, and SQLAlchemy ORM (`models.py`), plus automatic SQLite development fallback when PostgreSQL is offline.
  - Full recruiter workspace: Executive Dashboard, Drag-and-Drop Batch Upload Studio, Job Requisitions & Ranking Leaderboard, Searchable Talent Pool, 360° Candidate Profile, Side-by-Side Candidate Comparison (with radar chart), Skill & Pipeline Analytics (Chart.js), and CSV report export.

---

## Project Structure

```text
AI-Automated-Resume-Parser/
├── app.py                     # Flask application factory & error handlers
├── config.py                  # PostgreSQL + dev SQLite fallback & test configs
├── models.py                  # SQLAlchemy ORM models (JobRole, Candidate, ResumeDocument, ScreeningResult)
├── requirements.txt
├── .env.example
├── database/
│   └── schema.sql             # PostgreSQL DDL with JSONB & GIN indexes
├── nlp/
│   ├── text_extractor.py      # PDFPlumber, python-docx, DOC, TXT extraction
│   ├── skill_taxonomy.py      # Canonical skill taxonomy, aliases & categorization
│   ├── resume_parser.py       # spaCy NER + PhraseMatcher resume parser
│   └── matcher.py             # Weighted skill + TF-IDF semantic screening engine
├── routes/
│   ├── web.py                 # Server-rendered Flask pages
│   └── api.py                 # RESTful JSON + CSV export API endpoints
├── services/
│   ├── screening_service.py   # Resume ingestion, DB persistence & analytics
│   └── demo_seeder.py         # Sample PDF/DOCX generator & workspace seeder
├── templates/                 # Jinja2 HR workspace templates
├── static/                    # CSS & client-side JavaScript
└── tests/                     # Pytest unit & integration test suite
```

---

## Quick Start

### 1. Environment & Dependencies

```bash
cd AI-Automated-Resume-Parser
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. PostgreSQL Configuration

Create a PostgreSQL database and apply the schema (or copy `.env.example` to `.env`):

```bash
cp .env.example .env
psql -U postgres -c "CREATE DATABASE resume_parser_db;"
psql -U postgres -d resume_parser_db -f database/schema.sql
```

> **Note:** In development, if PostgreSQL is not running locally (`localhost:5432`), `config.py` automatically falls back to `instance/resume_parser.db` (SQLite) unless `DB_FALLBACK_TO_SQLITE=false` is set in `.env`.

### 3. Run the Web Application

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser. Click **Load Sample Resumes (PDF/DOCX)** on the dashboard to generate and parse 4 realistic PDF/DOCX resumes immediately, or upload your own resumes.

### 4. Run Automated Tests

```bash
pytest -v
```

---

## Key REST API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, active DB engine, and spaCy pipeline status |
| `POST` | `/api/resumes/upload` | Batch upload `.pdf`/`.docx`/`.doc`/`.txt` resumes, parse & screen |
| `GET` | `/api/candidates` | Search, filter (`q`, `skill`, `min_exp`, `education`), and sort candidates |
| `GET` | `/api/candidates/<id>` | Retrieve full parsed profile, raw text, and job screenings |
| `DELETE` | `/api/candidates/<id>` | Delete candidate record and stored resume file |
| `GET/POST` | `/api/jobs` | List or create job requisitions (auto-screens existing talent pool) |
| `PATCH/DELETE` | `/api/jobs/<id>` | Update or delete a job requisition |
| `POST` | `/api/jobs/<id>/screen-all` | Re-score all candidates against a job role |
| `GET` | `/api/jobs/<id>/export` | Download ranked candidate screening report as CSV |
| `PATCH` | `/api/screenings/<id>/status` | Update HR workflow status (`Shortlisted`, `Interview`, `Hired`, `Rejected`) & notes |
| `GET` | `/api/analytics` | Recruitment pipeline KPIs, skill counts, and job statistics |
