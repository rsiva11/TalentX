"""Deterministic, explainable resume checks; no claims of recruiter endorsement."""
import re
from datetime import datetime, timezone

from app.schemas.ats_schema import ATSResult, ATSSuggestion


SECTIONS = {
    "experience": r"(?im)^\\s*(?:work |professional )?experience\\s*:?",
    "education": r"(?im)^\\s*education\\s*:?",
    "skills": r"(?im)^\\s*(?:technical )?skills\\s*:?",
    "projects": r"(?im)^\\s*projects?\\s*:?",
}
ACTION = re.compile(r"\\b(?:built|developed|led|optimized|implemented|delivered|designed|automated|improved)\\b", re.I)
METRIC = re.compile(r"(?<!\\w)(?:\\d+(?:\\.\\d+)?%|\\d+(?:,\\d{3})+|\\d+\\s*(?:users|hours|ms|projects))\\b", re.I)
EMAIL = re.compile(r"(?i)\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b")
PHONE = re.compile(r"(?<!\\d)(?:\\+?\\d[\\d ()-]{7,}\\d)(?!\\d)")


def analyze(text: str, resume_id: str, *, skills: list[str] | None = None,
            job_id: str | None = None) -> ATSResult:
    found = {name: bool(re.search(pattern, text)) for name, pattern in SECTIONS.items()}
    extracted = bool(text.strip())
    sections = sum(found.values()) * 10
    contact = 10 * bool(EMAIL.search(text)) + 5 * bool(PHONE.search(text))
    substance = 10 * (len(text.split()) >= 180) + 10 * bool(ACTION.search(text)) + 10 * bool(METRIC.search(text))
    readability = 5 if extracted else 0
    skill_list = [s.strip() for s in (skills or []) if s.strip()]
    matching = [s for s in skill_list if re.search(r"(?<!\\w)" + re.escape(s) + r"(?!\\w)", text, re.I)]
    missing = [s for s in skill_list if s not in matching]
    # With no target job, allocate 10 points to general skills evidence.
    keywords = (round(10 * len(matching) / len(skill_list)) if skill_list else 10 * found["skills"])
    checks = {"sections": sections, "contact": contact, "content": substance,
              "text_extractability": readability, "job_skill_alignment": keywords}
    score = min(100, sum(checks.values()))
    suggestions = []
    if not extracted:
        suggestions.append(ATSSuggestion(area="extractability", priority="high",
                                         message="Provide a text-selectable PDF or DOCX; scanned pages may not be readable."))
    for name, present in found.items():
        if not present:
            suggestions.append(ATSSuggestion(area=name, priority="medium",
                                             message=f"Add a clearly labeled {name.title()} section when relevant."))
    if not EMAIL.search(text) or not PHONE.search(text):
        suggestions.append(ATSSuggestion(area="contact", priority="high",
                                         message="Include a professional email address and a reachable phone number."))
    if len(text.split()) < 180:
        suggestions.append(ATSSuggestion(area="content", priority="medium",
                                         message="Describe relevant achievements and responsibilities with specific details."))
    if not METRIC.search(text):
        suggestions.append(ATSSuggestion(area="impact", priority="medium",
                                         message="Quantify genuine achievements where possible; never invent metrics."))
    if missing:
        suggestions.append(ATSSuggestion(area="job_match", priority="medium",
                                         message="Review missing job skills and add only those you genuinely possess."))
    return ATSResult(
        resume_id=resume_id, score=score, checks=checks,
        matched_skills=matching, missing_skills=missing, suggestions=suggestions,
        job_id=job_id, analyzed_at=datetime.now(timezone.utc),
        builder_path=f"/candidate/resume-builder?resume_id={resume_id}",
    )
