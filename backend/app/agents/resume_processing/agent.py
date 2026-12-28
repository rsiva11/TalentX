"""Internal candidate-owned extraction; no automated hiring decisions."""
from bson import ObjectId

from app.agents.resume_processing.prompts import PROMPT_VERSION, extraction_prompt
from app.agents.resume_processing.schemas import ResumeProfile
from app.core.exceptions import BadRequestException, NotFoundException
from app.inference.contracts import InvalidModelOutput

MAX_AGENT_TEXT = 12000


class ResumeProcessingAgent:
    def __init__(self, repository, gateway):
        self.repository = repository
        self.gateway = gateway

    async def run(self, candidate_id: ObjectId, resume_id: ObjectId) -> ResumeProfile:
        """Caller must authenticate candidate_id before invoking this internal API."""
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
            {"version": PROMPT_VERSION, "profile": profile.model_dump()},
        )
        if not saved:
            raise NotFoundException("Resume changed or no longer exists")
        return profile
