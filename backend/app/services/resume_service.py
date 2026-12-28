"""Verified-candidate resume upload, extraction, private GridFS storage and retrieval.""" 
import asyncio
import hashlib
import io
import re
from pathlib import PurePath

from bson import ObjectId
from fastapi import UploadFile
from gridfs import AsyncGridFSBucket, NoFile
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException, UnauthorizedException
from app.repositories.audit_repository import AuditEvent, AuditRepository
from app.repositories.resume_repository import ResumeRepository
from app.repositories.user_repository import UserRepository
from app.schemas.resume_schema import ResumeListResponse, ResumeResponse
from app.security.jwt_manager import decode_access_token
from app.services.resume_extraction_service import extract_resume

BUCKET = "candidate_resume_files"
ACCEPTED_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
SAFE_NAME = re.compile(r"^[^\\/\x00-\x1f\x7f]{1,180}$")


class ResumeService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.users = UserRepository(db)
        self.resumes = ResumeRepository(db)
        self.audit = AuditRepository(db)
        self.bucket = AsyncGridFSBucket(db, bucket_name=BUCKET)
        self.files = db[f"{BUCKET}.files"]

    async def _candidate(self, token: str) -> ObjectId:
        owner = decode_access_token(token)
        user = await self.users.by_id(owner)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException()
        if user.get("account_type") != "candidate" or user.get("email_verified") is not True:
            raise ForbiddenException("Verified candidate account required")
        return owner

    @staticmethod
    def _filename(filename: str | None, content_type: str | None) -> tuple[str, str]:
        if not filename or not SAFE_NAME.fullmatch(filename) or filename != PurePath(filename).name:
            raise BadRequestException("Invalid resume filename")
        extension = filename.rpartition(".")[2].lower()
        if extension not in ACCEPTED_TYPES:
            raise BadRequestException("Resume must be PDF or DOCX")
        if content_type not in (ACCEPTED_TYPES[extension], "application/octet-stream", None):
            raise BadRequestException("Resume content type does not match extension")
        return filename, extension

    async def upload(self, token: str, file: UploadFile) -> ResumeResponse:
        owner = await self._candidate(token)
        filename, extension = self._filename(file.filename, file.content_type)
        maximum = get_settings().max_upload_size_mb * 1024 * 1024
        content = await file.read(maximum + 1)
        if not content or len(content) > maximum:
            raise BadRequestException("Resume is empty or exceeds maximum upload size")
        extracted = await asyncio.to_thread(extract_resume, content, extension)
        content_hash = hashlib.sha256(content).hexdigest()
        file_id = await self.bucket.upload_from_stream(
            filename, io.BytesIO(content), metadata={
                "candidate_id": owner, "sha256": content_hash,
                "content_type": ACCEPTED_TYPES[extension],
            },
        )
        try:
            record = await self.resumes.create(owner, {
                "file_id": file_id, "filename": filename,
                "content_type": ACCEPTED_TYPES[extension],
                "size_bytes": len(content), "sha256": content_hash,
                "extracted_text": extracted,
                "extraction_status": "extracted" if extracted else "no_text",
            })
        except BaseException:
            await self.bucket.delete(file_id)
            raise
        await self.audit.record(AuditEvent.RESUME_UPLOADED, actor_id=owner, target_id=record["_id"])
        return ResumeResponse.model_validate(record)

    async def list(self, token: str, limit: int, offset: int) -> ResumeListResponse:
        owner = await self._candidate(token)
        items, count = await self.resumes.list(owner, limit, offset)
        return ResumeListResponse(
            resumes=[ResumeResponse.model_validate(item) for item in items],
            total=count, limit=limit, offset=offset,
        )

    async def get(self, token: str, resume_id: ObjectId) -> ResumeResponse:
        owner = await self._candidate(token)
        record = await self.resumes.get(owner, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        return ResumeResponse.model_validate(record)

    async def download(self, token: str, resume_id: ObjectId) -> tuple[bytes, str, str]:
        owner = await self._candidate(token)
        record = await self.resumes.get(owner, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        file_meta = await self.files.find_one({
            "_id": record["file_id"], "metadata.candidate_id": owner,
        })
        if file_meta is None:
            raise NotFoundException("Resume file not found")
        if file_meta["length"] > get_settings().max_upload_size_mb * 1024 * 1024:
            raise BadRequestException("Stored resume exceeds size limit")
        try:
            stream = await self.bucket.open_download_stream(record["file_id"])
            data = await stream.read()
        except NoFile:
            raise NotFoundException("Resume file not found") from None
        if len(data) != record["size_bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise BadRequestException("Resume integrity verification failed")
        return data, record["content_type"], record["filename"]

    async def process(self, token: str, resume_id: ObjectId):
        owner = await self._candidate(token)
        from app.orchestration.workflows.resume_graph import process_candidate_resume
        return await process_candidate_resume(self.db, owner, resume_id)

    async def delete(self, token: str, resume_id: ObjectId) -> None:
        owner = await self._candidate(token)
        record = await self.resumes.get(owner, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        # Remove searchable vectors BEFORE removing the authoritative Mongo record.
        # If vector deletion fails, the candidate can retry instead of leaving an
        # orphaned, still-searchable vector after a successful API deletion.
        from app.database.chromadb import get_vector_store
        if record.get("processing") is not None:
            await get_vector_store().delete_source(str(owner), str(resume_id))
        deleted = await self.resumes.delete(owner, resume_id)
        if not deleted:
            raise NotFoundException("Resume not found")
        try:
            await self.bucket.delete(record["file_id"])
        except NoFile:
            pass
        await self.audit.record(AuditEvent.RESUME_DELETED, actor_id=owner, target_id=resume_id)
