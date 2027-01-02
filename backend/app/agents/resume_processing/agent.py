"""Candidate-owned structured extraction with optional private vector indexing."""
import re

from bson import ObjectId

from app.agents.resume_processing.prompts import PROMPT_VERSION, extraction_prompt
from app.agents.resume_processing.schemas import ResumeProfile
from app.core.exceptions import BadRequestException, NotFoundException
from app.inference.contracts import InvalidModelOutput
from app.guardrails.input.prompt_injection_guard import inspect_untrusted_text
from app.security.pii_protection import contains_pii, contains_marker, redact_text

MAX_AGENT_TEXT = 12000
_EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<![\w\d])(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?\d(?:[ .-]?\d){9,13}(?![\w\d])")

from app.observability.agent_metrics import monitor_agent



def searchable_skills(profile: ResumeProfile) -> str:
    """Never index resumes, names, contact details or unreviewed freeform summaries."""
    skills = []
    for item in profile.skills:
        skill = " ".join(item.quote.split())
        if (
            2 <= len(skill) <= 80
            and not contains_pii(skill)
            and not contains_marker(skill)
            and not (profile.name and profile.name.quote.casefold() in skill.casefold())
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

    @monitor_agent("resume_processing")
    async def run(self, candidate_id: ObjectId, resume_id: ObjectId, *, known_name: str = "") -> ResumeProfile:
        """Caller must authenticate candidate_id; vectors remain private to that ID."""
        record = await self.repository.get(candidate_id, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        text = record.get("extracted_text", "")
        if not text.strip() or len(text) > MAX_AGENT_TEXT:
            raise BadRequestException("Resume text is empty or exceeds agent limit")
        inspect_untrusted_text(text)
        minimized = redact_text(text, known_names=(known_name,))
        profile, _ = await self.gateway.generate_json(extraction_prompt(minimized), ResumeProfile)
        if any((profile.name, profile.email, profile.phone)):
            raise InvalidModelOutput("Model must not generate identity fields")
        for value in profile.model_dump().values():
            entries = value if isinstance(value, list) else [value]
            for entry in entries:
                if entry is not None and (
                    not entry["quote"].strip() or entry["quote"] not in minimized
                    or entry["quote"] not in text or contains_marker(entry["quote"])
                    or contains_pii(entry["quote"], known_names=(known_name,))
                ):
                    raise InvalidModelOutput("Resume evidence is not grounded")
        # Restore only exact owner-local evidence, never generated identity claims.
        identity = {}
        if known_name.strip() and len(known_name.strip()) <= 160:
            match = re.search(r"(?<!\w)" + re.escape(known_name.strip()) + r"(?!\w)", text, re.I)
            if match:
                identity["name"] = {"quote": match.group()}
        for field, pattern in (("email", _EMAIL), ("phone", _PHONE)):
            match = pattern.search(text)
            if match and len(match.group()) <= 500:
                identity[field] = {"quote": match.group()}
        profile = ResumeProfile.model_validate({**profile.model_dump(), **identity})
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
