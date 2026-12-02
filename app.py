"""Application factory and entry point for the AI-Based Automated Resume Parser & Screening System."""

from __future__ import annotations
from dotenv import load_dotenv
import logging
import os

from flask import Flask, jsonify, render_template, request

from config import Config
from models import db
from nlp.resume_parser import ResumeParser
from routes.api import api_bp
from routes.web import web_bp
from services.demo_seeder import ensure_default_jobs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["INSTANCE_DIR"], exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["SAMPLE_RESUMES_DIR"], exist_ok=True)

    db.init_app(app)

    # Initialize shared spaCy ResumeParser once per application instance
    app.extensions["resume_parser"] = ResumeParser(
        model_name=app.config.get("SPACY_MODEL", "en_core_web_sm")
    )

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_globals():
        return {
            "app_name": "TalentPulse AI",
            "app_full_title": "AI-Based Automated Resume Parser & Candidate Screening System",
            "db_engine": app.config.get("ACTIVE_DB_ENGINE", "PostgreSQL"),
        }

    @app.errorhandler(404)
    def not_found(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return render_template("error.html", code=404, message="The requested page was not found."), 404

    @app.errorhandler(413)
    def file_too_large(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413
        return render_template("error.html", code=413, message="Uploaded file exceeds the 16 MB size limit."), 413

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            ensure_default_jobs()

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=app.config.get("DEBUG", True))
