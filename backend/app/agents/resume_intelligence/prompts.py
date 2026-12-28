"""Safe non-generative guidance for grounded resume questions."""
from app.agents.career_coach.prompts import action_for_skill

GUIDANCE_VERSION = "resume-chat-v1"

BUILDING_TIPS = (
    "Use a simple single-column layout with standard section headings: Skills, Experience, Education, and Projects.",
    "Prefer selectable-text DOCX or PDF files and check the exported text can be copied accurately.",
    "Describe truthful, specific achievements with action verbs; include verifiable metrics only when available.",
    "Include relevant skills naturally in experience or projects; do not stuff keywords or claim skills you lack.",
    "Use TalentX Resume Builder to create or update an editable draft and export an ATS-friendly template.",
)

def classify_topic(question: str) -> str:
    q = question.casefold()
    if any(word in q for word in ("upskill", "learn", "course", "training", "skill gap",
                                   "skill gaps", "improve my skill", "roadmap", "study")):
        return "upskilling"
    if any(word in q for word in ("build", "template", "format", "section", "rewrite",
                                   "bullet", "resume writing", "cv writing", "layout",
                                   "ats-friendly resume", "ats ready resume", "improve my resume")):
        return "resume_building"
    if any(word in q for word in ("ats", "score", "keyword", "screening", "readiness")):
        return "ats"
    return "general"
