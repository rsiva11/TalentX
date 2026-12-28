"""Candidate-owned structured extraction with optional private vector indexing."""
import re

from bson import ObjectId

from app.agents.resume_processing.prompts import PROMPT_VERSION, extraction_prompt
from app.agents.resume_processing.schemas import ResumeProfile
from app.core.exceptions import BadRequestException, NotFoundException
from app.inference.contracts import InvalidModelOutput

MAX_AGENT_TEXT = 12000
_EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")


def searchable_skills(profile: ResumeProfile) -> str:
    """Never index resumes, names, contact details or unreviewed freeform summaries."""
    skills = []
    for item in profile.skills:
        skill = " ".join(item.quote.split())
        if (
            2 <= len(skill) <= 80
            and not _EMAIL.search(skill)
            and not _PHONE.search(skill)
            and not any(ord(c) < 32 for c in skill)
            and skill not in skills
        ):
            skills.append(skill)
    return "Skills: " + ", ".join(skills) if skills else ""


class ResumeProcessingAgent:
    def __init__(self, repository, gateway, vector_store=None):
        self.repository = repository
        self.gateway = gateway
        self.vector_store = vector_store

    async def run(self, candidate_id: ObjectId, resume_id: ObjectId) -> ResumeProfile:
        """Caller must authenticate candidate_id; vectors remain private to that ID."""
        record = await self.repository.get(candidate_id, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        text = record.get("extracted_text", "")
        if not text.strip() or len(text) > MAX_AGENT_TEXT:
            raise BadRequestException("Resume text is empty or exceeds agent limit")
        profile, _ = await self.gateway.generate_json(extraction_prompt(text), ResumeProfile)
        for value in profile.model_dump().values():
            entries = value if isinstance(value, list) else [value]
            for entry in entries:
                if entry is not None and (
                    not entry["quote"].strip() or entry["quote"] not in text
                ):
                    raise InvalidModelOutput("Resume evidence is not grounded")
        saved = await self.repository.save_processing(
            candidate_id, resume_id, record["sha256"],
            {"version": PROMPT_VERSION, "profile": profile.model_dump(), "index_status": "pending"},
        )
        if not saved:
            raise NotFoundException("Resume changed or no longer exists")
        if self.vector_store is not None:
            # Candidate ID, NOT company tenant, is the private index scope.
            skills = searchable_skills(profile)
            await self.vector_store.delete_source(str(candidate_id), str(resume_id))
            if skills:
                await self.vector_store.upsert(str(candidate_id), str(resume_id), "skills", skills)
            updated = await self.repository.mark_indexed(candidate_id, resume_id, record["sha256"])
            if not updated:
                await self.vector_store.delete_source(str(candidate_id), str(resume_id))
                raise NotFoundException("Resume changed or no longer exists")
        return profile
