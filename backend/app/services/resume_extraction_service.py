"""Bounded, text-only PDF/DOCX extraction; never execute document content.""" 
import io
import zipfile

import pymupdf
from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from app.core.exceptions import BadRequestException
from app.guardrails.input.document_upload_guard import validate_document

MAX_PAGES = 75
MAX_TEXT_CHARS = 150_000
MAX_DOCX_PARTS = 600
MAX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024


def _extract_pdf(data: bytes) -> str:
    if not data.startswith(b"%PDF-"):
        raise BadRequestException("PDF signature does not match file extension")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.is_encrypted:
                raise BadRequestException("Password-protected PDF resumes are not supported")
            if document.page_count == 0 or document.page_count > MAX_PAGES:
                raise BadRequestException("PDF page count is outside accepted limits")
            parts = []
            used = 0
            for page in document:
                text = page.get_text("text")
                used += len(text)
                if used > MAX_TEXT_CHARS:
                    raise BadRequestException("Resume text exceeds extraction limit")
                parts.append(text)
            return "\n".join(parts).strip()
    except BadRequestException:
        raise
    except (ValueError, RuntimeError, TypeError):
        raise BadRequestException("Invalid or unreadable PDF resume") from None


def _extract_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            parts = archive.infolist()
            if len(parts) > MAX_DOCX_PARTS or sum(item.file_size for item in parts) > MAX_UNCOMPRESSED_BYTES:
                raise BadRequestException("DOCX archive exceeds safety limits")
            if any(item.flag_bits & 1 for item in parts):
                raise BadRequestException("Encrypted DOCX files are not supported")
            names = {item.filename for item in parts}
            if not {"[Content_Types].xml", "word/document.xml"} <= names:
                raise BadRequestException("Invalid DOCX structure")
            # Macro-enabled and active package content must not be accepted.
            if any(name.endswith((".bin", ".exe", ".js", ".vbs")) for name in names):
                raise BadRequestException("Active document content is not supported")
            document = Document(io.BytesIO(data))
            text_parts = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    text_parts.extend(cell.text for cell in row.cells)
            extracted = "\n".join(text_parts).strip()
            if len(extracted) > MAX_TEXT_CHARS:
                raise BadRequestException("Resume text exceeds extraction limit")
            return extracted
    except BadRequestException:
        raise
    except (zipfile.BadZipFile, PackageNotFoundError, ValueError, KeyError, OSError, RuntimeError, TypeError):
        raise BadRequestException("Invalid or unreadable DOCX resume") from None


def extract_resume(data: bytes, extension: str) -> str:
    validate_document(data, extension)
    if extension == "pdf":
        return _extract_pdf(data)
    if extension == "docx":
        return _extract_docx(data)
    raise BadRequestException("Only PDF and DOCX resumes are supported")
