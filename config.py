import logging
import os
import socket
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

logger = logging.getLogger(__name__)


def _is_tcp_port_open(host: str, port: int, timeout: float = 0.8) -> bool:
    """Return True if a TCP service (e.g. PostgreSQL) is accepting connections."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def resolve_database_uri(
    instance_dir: str,
    db_type: str,
    database_url: str | None,
    host: str,
    port: int,
    user: str,
    password: str,
    db_name: str,
    fallback_to_sqlite: bool = True,
) -> tuple[str, str]:
    """
    Resolve the active SQLAlchemy database URI and engine label.

    Prioritizes explicit DATABASE_URL or PostgreSQL configuration, with an
    optional development fallback to SQLite if PostgreSQL is unreachable.
    """
    sqlite_uri = f"sqlite:///{os.path.join(instance_dir, 'resume_parser.db')}"

    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
        engine_label = "PostgreSQL" if "postgresql" in database_url else "SQLite"
        return database_url, engine_label

    if db_type == "sqlite":
        return sqlite_uri, "SQLite"

    postgres_uri = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db_name}"

    if _is_tcp_port_open(host, port):
        return postgres_uri, "PostgreSQL"

    if fallback_to_sqlite:
        logger.warning(
            "PostgreSQL not reachable at %s:%s. Falling back to local SQLite (%s). "
            "Set DB_FALLBACK_TO_SQLITE=false to enforce strict PostgreSQL connections.",
            host,
            port,
            sqlite_uri,
        )
        return sqlite_uri, "SQLite (Dev Fallback)"

    return postgres_uri, "PostgreSQL"


class Config:
    """Base application configuration."""

    BASE_DIR = BASE_DIR
    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    DATABASE_DIR = os.path.join(BASE_DIR, "database")
    SAMPLE_RESUMES_DIR = os.path.join(BASE_DIR, "sample_data")

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-resume-parser-2026-change-me")
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"

    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "16")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}

    SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")
    AUTO_SHORTLIST_THRESHOLD = float(os.getenv("AUTO_SHORTLIST_THRESHOLD", "72.0"))

    DB_TYPE = os.getenv("DB_TYPE", "postgresql").lower()
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    DB_NAME = os.getenv("DB_NAME", "resume_parser_db")
    DB_FALLBACK_TO_SQLITE = os.getenv("DB_FALLBACK_TO_SQLITE", "true").lower() == "true"

    SQLALCHEMY_DATABASE_URI, ACTIVE_DB_ENGINE = resolve_database_uri(
        instance_dir=INSTANCE_DIR,
        db_type=DB_TYPE,
        database_url=os.getenv("DATABASE_URL"),
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        db_name=DB_NAME,
        fallback_to_sqlite=DB_FALLBACK_TO_SQLITE,
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {"pool_pre_ping": True, "pool_recycle": 300}
        if SQLALCHEMY_DATABASE_URI.startswith("postgresql")
        else {}
    )


class TestingConfig(Config):
    """Isolated configuration for automated pytest runs."""

    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    ACTIVE_DB_ENGINE = "SQLite (Test)"
    SQLALCHEMY_ENGINE_OPTIONS = {}
