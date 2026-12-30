"""Versioned plain-text recruitment templates; never include internal scores."""
from hashlib import sha256
from json import dumps, loads
from pathlib import Path

from cryptography.fernet import Fernet
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.core.config import BASE_DIR

TEMPLATES = Environment(
    loader=FileSystemLoader(str(Path(BASE_DIR) / "resources" / "email_templates")),
    undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True,
)
SUBJECTS = {
    "assessment_invitation": "TalentX - Assessment invitation",
    "application_status": "TalentX - Application status update",
    "offer_letter": "TalentX - Offer letter from your recruiter",
    "interview_reminder": "TalentX - Interview reminder",
}


def render(kind, **context):
    return SUBJECTS[kind], TEMPLATES.get_template(kind + ".txt").render(**context)


def encoded(payload):
    return dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def digest(payload):
    return sha256(encoded(payload)).hexdigest()


def seal(settings, payload):
    return Fernet(settings.data_encryption_key.get_secret_value().encode()).encrypt(encoded(payload))


def unseal(settings, ciphertext):
    return loads(Fernet(settings.data_encryption_key.get_secret_value().encode()).decrypt(ciphertext))
