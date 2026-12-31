"""Candidate profile photo storage in owner-restricted GridFS.""" 
import asyncio
import io

import pymupdf
from bson import ObjectId
from fastapi import UploadFile
from gridfs import AsyncGridFSBucket, NoFile
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import BadRequestException, NotFoundException
from app.security.candidate_access import candidate_owner_id, candidate_resource_id

BUCKET_NAME = "candidate_profile_pictures"
MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 16_000_000
TYPES = {"image/jpeg": "jpeg", "image/png": "png"}


class CandidatePictureStore:
    def __init__(self, db: AsyncDatabase):
        self.bucket = AsyncGridFSBucket(db, bucket_name=BUCKET_NAME)
        self.files = db[f"{BUCKET_NAME}.files"]

    @staticmethod
    def validate_image(content: bytes, mime: str) -> None:
        if mime == "image/jpeg" and not content.startswith(b"\xff\xd8\xff"):
            raise BadRequestException("Invalid JPEG image signature")
        if mime == "image/png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise BadRequestException("Invalid PNG image signature")
        try:
            image = pymupdf.Pixmap(content)
            if image.width <= 0 or image.height <= 0 or image.width * image.height > MAX_PIXELS:
                raise BadRequestException("Profile image dimensions are invalid")
        except BadRequestException:
            raise
        except (RuntimeError, ValueError, TypeError):
            raise BadRequestException("Invalid or unreadable profile image") from None

    async def upload(self, owner: ObjectId, file: UploadFile) -> ObjectId:
        mime = file.content_type
        if mime not in TYPES:
            raise BadRequestException("Only JPEG or PNG profile pictures are supported")
        content = await file.read(MAX_BYTES + 1)
        if not content or len(content) > MAX_BYTES:
            raise BadRequestException("Profile picture must be at most 2 MB")
        await asyncio.to_thread(self.validate_image, content, mime)
        file_id = await self.bucket.upload_from_stream(
            "profile." + TYPES[mime], io.BytesIO(content),
            metadata={"candidate_id": candidate_owner_id(owner), "content_type": mime},
        )
        return file_id

    async def download(self, owner: ObjectId, picture_id: ObjectId) -> tuple[bytes, str]:
        item = await self.files.find_one({
            "_id": candidate_resource_id(picture_id), "metadata.candidate_id": candidate_owner_id(owner),
        })
        if item is None:
            raise NotFoundException("Profile picture not found")
        if item["length"] > MAX_BYTES:
            raise BadRequestException("Stored profile image exceeds size limit")
        try:
            stream = await self.bucket.open_download_stream(picture_id)
            data = await stream.read()
        except NoFile:
            raise NotFoundException("Profile picture not found") from None
        if len(data) != item["length"]:
            raise BadRequestException("Profile image storage integrity failed")
        return data, item["metadata"]["content_type"]

    async def delete(self, owner: ObjectId, picture_id: ObjectId) -> None:
        item = await self.files.find_one({
            "_id": candidate_resource_id(picture_id), "metadata.candidate_id": candidate_owner_id(owner),
        })
        if item is None:
            return
        try:
            await self.bucket.delete(picture_id)
        except NoFile:
            pass
