from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import JSON, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB

db = SQLAlchemy()

# Use native JSONB on PostgreSQL and standard JSON on SQLite/other dialects.
PortableJSON = JSON().with_variant(JSONB, "postgresql")


def _utcnow() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class JobRole(db.Model):
    """Represents an open job requisition used for AI candidate screening."""

    __tablename__ = "job_roles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    department = db.Column(db.String(120), nullable=False, default="Engineering")
    location = db.Column(db.String(120), nullable=False, default="Remote / Hybrid")
    employment_type = db.Column(db.String(60), nullable=False, default="Full-Time")
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(PortableJSON, nullable=False, default=list)
    preferred_skills = db.Column(PortableJSON, nullable=False, default=list)
    min_experience_years = db.Column(db.Float, nullable=False, default=0.0)
    required_education = db.Column(db.String(60), nullable=False, default="Bachelors")
    shortlist_threshold = db.Column(db.Float, nullable=False, default=72.0)
    status = db.Column(db.String(30), nullable=False, default="Open", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    screenings = db.relationship(
        "ScreeningResult",
        back_populates="job_role",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def to_dict(self) -> dict:
        """Serialize JobRole for JSON API responses."""
        return {
            "id": self.id,
            "title": self.title,
            "department": self.department,
            "location": self.location,
            "employment_type": self.employment_type,
            "description": self.description,
            "required_skills": self.required_skills or [],
            "preferred_skills": self.preferred_skills or [],
            "min_experience_years": self.min_experience_years,
            "required_education": self.required_education,
            "shortlist_threshold": self.shortlist_threshold,
            "status": self.status,
            "screening_count": len(self.screenings),
            "shortlisted_count": sum(
                1 for s in self.screenings if s.hr_status in ("Shortlisted", "Interview", "Hired")
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Candidate(db.Model):
    """Represents a parsed candidate profile extracted from a resume."""

    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(180), nullable=False)
    email = db.Column(db.String(200), index=True)
    phone = db.Column(db.String(60))
    location = db.Column(db.String(150))
    linkedin_url = db.Column(db.String(300))
    github_url = db.Column(db.String(300))
    portfolio_url = db.Column(db.String(300))
    summary = db.Column(db.Text)
    total_experience_years = db.Column(db.Float, nullable=False, default=0.0)
    highest_education = db.Column(db.String(80), nullable=False, default="Not Specified")
    skills = db.Column(PortableJSON, nullable=False, default=list)
    categorized_skills = db.Column(PortableJSON, nullable=False, default=dict)
    education_entries = db.Column(PortableJSON, nullable=False, default=list)
    experience_entries = db.Column(PortableJSON, nullable=False, default=list)
    certifications = db.Column(PortableJSON, nullable=False, default=list)
    projects = db.Column(PortableJSON, nullable=False, default=list)
    parser_confidence = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    resumes = db.relationship(
        "ResumeDocument",
        back_populates="candidate",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    screenings = db.relationship(
        "ScreeningResult",
        back_populates="candidate",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def primary_resume(self):
        """Return the most recently uploaded resume document."""
        if not self.resumes:
            return None
        return sorted(self.resumes, key=lambda r: r.uploaded_at or _utcnow(), reverse=True)[0]

    def to_dict(self, include_raw_text: bool = False) -> dict:
        """Serialize Candidate profile for JSON API responses."""
        resume = self.primary_resume
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "linkedin_url": self.linkedin_url,
            "github_url": self.github_url,
            "portfolio_url": self.portfolio_url,
            "summary": self.summary,
            "total_experience_years": self.total_experience_years,
            "highest_education": self.highest_education,
            "skills": self.skills or [],
            "categorized_skills": self.categorized_skills or {},
            "education_entries": self.education_entries or [],
            "experience_entries": self.experience_entries or [],
            "certifications": self.certifications or [],
            "projects": self.projects or [],
            "parser_confidence": self.parser_confidence,
            "resume_filename": resume.original_filename if resume else None,
            "extraction_method": resume.extraction_method if resume else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_raw_text and resume:
            data["raw_text"] = resume.raw_text
        return data


class ResumeDocument(db.Model):
    """Stores uploaded resume file metadata and extracted plain text."""

    __tablename__ = "resume_documents"

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(
        db.Integer, db.ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False
    )
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    file_extension = db.Column(db.String(20), nullable=False)
    file_size_bytes = db.Column(db.Integer, nullable=False, default=0)
    raw_text = db.Column(db.Text, nullable=False)
    extraction_method = db.Column(db.String(80), nullable=False)
    page_count = db.Column(db.Integer, nullable=False, default=1)
    uploaded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    candidate = db.relationship("Candidate", back_populates="resumes")


class ScreeningResult(db.Model):
    """Stores candidate-to-job AI screening scores and HR shortlisting state."""

    __tablename__ = "screening_results"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_role_id", name="uq_candidate_job_screening"),
    )

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(
        db.Integer, db.ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False
    )
    job_role_id = db.Column(
        db.Integer, db.ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False
    )
    overall_score = db.Column(db.Float, nullable=False, default=0.0, index=True)
    required_skills_score = db.Column(db.Float, nullable=False, default=0.0)
    preferred_skills_score = db.Column(db.Float, nullable=False, default=0.0)
    semantic_score = db.Column(db.Float, nullable=False, default=0.0)
    experience_score = db.Column(db.Float, nullable=False, default=0.0)
    education_score = db.Column(db.Float, nullable=False, default=0.0)
    matched_required_skills = db.Column(PortableJSON, nullable=False, default=list)
    missing_required_skills = db.Column(PortableJSON, nullable=False, default=list)
    matched_preferred_skills = db.Column(PortableJSON, nullable=False, default=list)
    ai_verdict = db.Column(db.String(40), nullable=False, default="Partial Fit")
    ai_summary = db.Column(db.Text)
    hr_status = db.Column(db.String(40), nullable=False, default="New", index=True)
    recruiter_notes = db.Column(db.Text, default="")
    screened_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    candidate = db.relationship("Candidate", back_populates="screenings")
    job_role = db.relationship("JobRole", back_populates="screenings")

    def to_dict(self) -> dict:
        """Serialize ScreeningResult with nested candidate summary."""
        return {
            "id": self.id,
            "candidate_id": self.candidate_id,
            "job_role_id": self.job_role_id,
            "candidate_name": self.candidate.full_name if self.candidate else None,
            "candidate_email": self.candidate.email if self.candidate else None,
            "job_title": self.job_role.title if self.job_role else None,
            "overall_score": round(self.overall_score, 1),
            "breakdown": {
                "required_skills": round(self.required_skills_score, 1),
                "preferred_skills": round(self.preferred_skills_score, 1),
                "semantic": round(self.semantic_score, 1),
                "experience": round(self.experience_score, 1),
                "education": round(self.education_score, 1),
            },
            "matched_required_skills": self.matched_required_skills or [],
            "missing_required_skills": self.missing_required_skills or [],
            "matched_preferred_skills": self.matched_preferred_skills or [],
            "ai_verdict": self.ai_verdict,
            "ai_summary": self.ai_summary,
            "hr_status": self.hr_status,
            "recruiter_notes": self.recruiter_notes or "",
            "screened_at": self.screened_at.isoformat() if self.screened_at else None,
        }
