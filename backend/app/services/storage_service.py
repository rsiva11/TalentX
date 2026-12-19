"""Tenant-scoped GridFS storage for TalentX recruitment documents.

Only trusted, authorized application services should construct this class.
Do not pass tenant_id directly from an untrusted HTTP request. GridFS operations
are not part of the domain repository transaction boundary.
"""
from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import PurePath
from typing import Final

from bson import ObjectId
from gridfs import AsyncGridFSBucket, NoFile
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, NotFoundException

BUCKET_NAME: Final[str] = "talentx_documents"
CONTENT_TYPES: Final[dict[str, str]] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}
SAFE_FILENAME = re.compile(r"^[^\\/\x00-\x1f\x7f]{1,180}$")


def _object_id(value: ObjectId | str) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    if not isinstance(value, str) or not ObjectId.is_valid(value):
        raise BadRequestException("Invalid document identifier")
    return ObjectId(value)


def _validated_filename(filename: str, allowed_extensions: set[str]) -> tuple[str, str]:
    if not isinstance(filename, str) or not SAFE_FILENAME.fullmatch(filename):
        raise BadRequestException("Invalid filename")
    if filename in {".", ".."} or filename != PurePath(filename).name:
        raise BadRequestException("Invalid filename")
    suffix = filename.rpartition(".")[2].lower()
    if not suffix or suffix not in allowed_extensions or suffix not in CONTENT_TYPES:
        raise BadRequestException("Unsupported document format")
    return filename, suffix


def _validate_content(content: bytes, extension: str) -> None:
    if extension == "pdf" and not content.startswith(b"%PDF-"):
        raise BadRequestException("PDF content does not match filename")
    if extension == "txt":
        try:
            content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise BadRequestException("Text document must be UTF-8") from None
    if extension == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
                if not {"[Content_Types].xml", "word/document.xml"} <= names:
                    raise BadRequestException("Invalid DOCX structure")
                if archive.testzip() is not None:
                    raise BadRequestException("Corrupt DOCX file")
        except (zipfile.BadZipFile, OSError):
            raise BadRequestException("Invalid DOCX file") from None


@dataclass(frozen=True, slots=True)
class StoredDocument:
    id: str
    tenant_id: str
    owner_id: str
    filename: str
    content_type: str
    size_bytes: int
    sha256: str
    uploaded_at: datetime


class StorageService:
    """File operations scoped to a server-verified tenant identity."""

    def __init__(self, database: AsyncDatabase, *, tenant_id: ObjectId):
        if not isinstance(tenant_id, ObjectId):
            raise ValueError("A verified tenant ObjectId is required")
        self._database = database
        self._tenant_id = tenant_id
        self._bucket = AsyncGridFSBucket(database, bucket_name=BUCKET_NAME)
        self._files = database[f"{BUCKET_NAME}.files"]

    async def upload(self, *, filename: str, content: bytes, owner_id: ObjectId) -> StoredDocument:
        """Store a bounded document with immutable tenant and owner metadata."""
        if not isinstance(owner_id, ObjectId):
            raise ValueError("A verified owner ObjectId is required")
        settings = get_settings()
        allowed = {extension.lower().lstrip(".") for extension in settings.allowed_file_extensions}
        clean_name, extension = _validated_filename(filename, allowed)
        if not isinstance(content, bytes) or not 0 < len(content) <= settings.max_upload_size_mb * 1024 * 1024:
            raise BadRequestException("Document is empty or exceeds configured upload size")
        _validate_content(content, extension)
        digest = hashlib.sha256(content).hexdigest()
        content_type = CONTENT_TYPES[extension]
        metadata = {
            "tenant_id": self._tenant_id,
            "owner_id": owner_id,
            "content_type": content_type,
            "sha256": digest,
        }
        file_id = await self._bucket.upload_from_stream(
            clean_name, io.BytesIO(content), metadata=metadata,
        )
        return StoredDocument(
            id=str(file_id), tenant_id=str(self._tenant_id), owner_id=str(owner_id),
            filename=clean_name, content_type=content_type, size_bytes=len(content),
            sha256=digest, uploaded_at=datetime.now(timezone.utc),
        )

    async def _get_file(self, document_id: str | ObjectId) -> dict:
        doc = await self._files.find_one({
            "_id": _object_id(document_id),
            "metadata.tenant_id": self._tenant_id,
        })
        if doc is None:
            raise NotFoundException("Document not found")
        return doc

    @staticmethod
    def _to_info(doc: dict) -> StoredDocument:
        metadata = doc["metadata"]
        uploaded = doc["uploadDate"]
        if uploaded.tzinfo is None:
            uploaded = uploaded.replace(tzinfo=timezone.utc)
        return StoredDocument(
            id=str(doc["_id"]), tenant_id=str(metadata["tenant_id"]),
            owner_id=str(metadata["owner_id"]), filename=doc["filename"],
            content_type=metadata["content_type"], size_bytes=doc["length"],
            sha256=metadata["sha256"], uploaded_at=uploaded,
        )

    async def get_info(self, document_id: str | ObjectId) -> StoredDocument:
        return self._to_info(await self._get_file(document_id))

    async def download(self, document_id: str | ObjectId) -> bytes:
        """Read a bounded, tenant-scoped document for authorized callers."""
        doc = await self._get_file(document_id)
        if doc["length"] > get_settings().max_upload_size_mb * 1024 * 1024:
            raise BadRequestException("Document exceeds download size limit")
        try:
            grid_out = await self._bucket.open_download_stream(doc["_id"])
            data = await grid_out.read()
        except NoFile:
            raise NotFoundException("Document not found") from None
        if len(data) != doc["length"] or hashlib.sha256(data).hexdigest() != doc["metadata"]["sha256"]:
            raise BadRequestException("Stored document failed integrity verification")
        return data

    async def delete(self, document_id: str | ObjectId) -> None:
        """Delete only a document owned by the authorized tenant."""
        doc = await self._get_file(document_id)
        try:
            await self._bucket.delete(doc["_id"])
        except NoFile:
            raise NotFoundException("Document not found") from None
