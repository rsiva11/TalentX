"""Secure resume builder drafts and downloadable, original ATS-friendly templates.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundException
from app.engines.resume_rendering_engine import TEMPLATES, render_docx, render_pdf
from app.repositories.resume_repository import ResumeRepository
from app.repositories.resume_version_repository import ResumeVersionRepository
from app.schemas.resume_builder_schema import (
    ResumeBuilderContent, ResumeDraftResponse, ResumeDraftSave, ResumeTemplateResponse, TemplateId,
)
from app.services.resume_service import ResumeService


class ResumeBuilderService:
    def __init__(self, db: AsyncDatabase):
        self.auth = ResumeService(db)
        self.uploads = ResumeRepository(db)
        self.drafts = ResumeVersionRepository(db)

    async def templates(self, token: str) -> list[ResumeTemplateResponse]:
        await self.auth._candidate(token)
        return [ResumeTemplateResponse(id=key, name=val[0], description=val[1],
                                       suitable_for=val[2]) for key, val in TEMPLATES.items()]

    async def download_template(self, token: str, template_id: TemplateId, format: str) -> tuple[bytes, str, str]:
        await self.auth._candidate(token)
        sample = ResumeBuilderContent(
            full_name="YOUR NAME", email="you@example.com", phone="+91 9000000000",
            location="City, Country", summary="Write a truthful career summary.",
            skills=["Your verified skill"],
            experience=[{"role": "Your Role", "company": "Company Name",
                         "dates": "Month YYYY - Month YYYY",
                         "bullets": ["Describe a real achievement and its measurable outcome."]}],
            education=[{"degree": "Your Degree", "institution": "Institution Name", "dates": "YYYY - YYYY"}],
            projects=[{"title": "Project Name", "details": "Describe your real contribution."}],
        )
        if format == "pdf":
            return render_pdf(sample, template_id), "application/pdf", f"{template_id}_template.pdf"
        if format == "docx":
            return (render_docx(sample, template_id),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    f"{template_id}_template.docx")
        raise ValueError("Unknown export format")

    async def save(self, token: str, body: ResumeDraftSave,
                   draft_id: ObjectId | None = None) -> ResumeDraftResponse:
        owner = await self.auth._candidate(token)
        if body.source_resume_id is not None and await self.uploads.get(
            owner, ObjectId(body.source_resume_id),
        ) is None:
            raise NotFoundException("Source resume not found")
        data = body.model_dump(mode="json")
        record = await (self.drafts.create(owner, data) if draft_id is None
                        else self.drafts.update(owner, draft_id, data))
        if record is None:
            raise NotFoundException("Resume draft not found")
        return ResumeDraftResponse.model_validate(record)

    async def get(self, token: str, draft_id: ObjectId) -> ResumeDraftResponse:
        owner = await self.auth._candidate(token)
        record = await self.drafts.get(owner, draft_id)
        if record is None:
            raise NotFoundException("Resume draft not found")
        return ResumeDraftResponse.model_validate(record)

    async def list(self, token: str) -> list[ResumeDraftResponse]:
        owner = await self.auth._candidate(token)
        return [ResumeDraftResponse.model_validate(doc) for doc in await self.drafts.list(owner)]

    async def export(self, token: str, draft_id: ObjectId, format: str) -> tuple[bytes, str, str]:
        draft = await self.get(token, draft_id)
        data = ResumeBuilderContent.model_validate(draft.content)
        if format == "pdf":
            return render_pdf(data, draft.template_id), "application/pdf", "resume.pdf"
        if format == "docx":
            return (render_docx(data, draft.template_id),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    "resume.docx")
        raise ValueError("Unknown export format")
