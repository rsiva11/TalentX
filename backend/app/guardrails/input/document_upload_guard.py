"""Fail-closed document admission before extraction or private storage.

Structural checks are not an antivirus scanner or a parser sandbox.
"""
import io
import re
import stat
import unicodedata
import zipfile
from pathlib import PureWindowsPath
from urllib.parse import urlsplit

import pymupdf
from lxml import etree

from app.core.exceptions import BadRequestException

MAX_PAGES = 75
MAX_DOCX_PARTS = 600
MAX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024
MAX_PDF_OBJECTS = 20_000
MAX_DOCUMENT_BYTES = 50 * 1024 * 1024
CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}
_PDF_ACTIVE = re.compile(
    r"/(?:JavaScript|JS|Launch|AA|OpenAction|EmbeddedFiles|EmbeddedFile|"
    r"RichMedia|XFA|SubmitForm|ImportData|GoToR|GoToE|AcroForm|"
    r"Rendition|Movie|Sound|FileAttachment|3D)(?![A-Za-z0-9])"
)
_PDF_NAME_ESCAPE = re.compile(r"#([0-9a-fA-F]{2})")
_ACTIVE_SUFFIXES = (".bin", ".exe", ".dll", ".js", ".vbs", ".ps1", ".bat",
                    ".cmd", ".msi", ".hta", ".scr", ".jar", ".html", ".htm", ".svg")
_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_DOCX_MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"


def validate_filename(filename: str | None, allowed_extensions: set[str],
                      content_type: str | None = None) -> tuple[str, str]:
    if (not isinstance(filename, str) or not 1 <= len(filename) <= 180
            or filename != filename.strip() or filename.endswith(".")
            or any(c in '<>:"/\\|?*' or unicodedata.category(c) in {"Cc", "Cs"}
                   or ord(c) in (*range(0x202A, 0x202F), *range(0x2066, 0x206A))
                   for c in filename)
            or PureWindowsPath(filename).is_reserved()):
        raise BadRequestException("Invalid document filename")
    stem, dot, extension = filename.rpartition(".")
    extension = extension.lower()
    if not dot or not stem.strip(". ") or extension not in allowed_extensions or extension not in CONTENT_TYPES:
        raise BadRequestException("Unsupported document format")
    if content_type not in (None, "application/octet-stream", CONTENT_TYPES[extension]):
        raise BadRequestException("Document content type does not match extension")
    return filename, extension


def validate_size(content: bytes, max_bytes: int) -> None:
    if not isinstance(content, bytes) or not 0 < len(content) <= min(max_bytes, MAX_DOCUMENT_BYTES):
        raise BadRequestException("Document is empty or exceeds upload size limit")


def _validate_pdf(content: bytes) -> None:
    if not content.startswith(b"%PDF-") or b"%%EOF" not in content[-1024:]:
        raise BadRequestException("Invalid PDF signature or trailer")
    with pymupdf.open(stream=content, filetype="pdf") as document:
        if document.is_encrypted or document.needs_pass:
            raise BadRequestException("Encrypted PDF documents are not supported")
        if document.is_repaired or not 1 <= document.page_count <= MAX_PAGES:
            raise BadRequestException("Invalid PDF structure or page count")
        if document.xref_length() > MAX_PDF_OBJECTS or document.embfile_count():
            raise BadRequestException("PDF contains too many objects or embedded files")
        for xref in range(1, document.xref_length()):
            source = document.xref_object(xref, compressed=True)
            decoded = _PDF_NAME_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), source)
            if _PDF_ACTIVE.search(decoded):
                raise BadRequestException("Active PDF content is not supported")
        # Ordinary web/mail links remain allowed; executable or local URLs do not.
        for page in document:
            for link in page.get_links():
                kind = link.get("kind")
                if kind == pymupdf.LINK_URI:
                    uri = link.get("uri", "")
                    if urlsplit(uri).scheme.lower() not in {"https", "http", "mailto"}:
                        raise BadRequestException("Unsafe PDF link")
                elif kind not in {pymupdf.LINK_GOTO, pymupdf.LINK_NONE}:
                    raise BadRequestException("Unsafe PDF action")


def _parse_xml(data: bytes):
    root = etree.fromstring(data, parser=etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False,
    ))
    if root.getroottree().docinfo.doctype:
        raise BadRequestException("Document XML must not contain a DTD")
    return root


def _validate_docx(content: bytes) -> None:
    if not content.startswith(b"PK\x03\x04"):
        raise BadRequestException("Invalid DOCX signature")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        parts = archive.infolist()
        if len(parts) > MAX_DOCX_PARTS or sum(p.file_size for p in parts) > MAX_UNCOMPRESSED_BYTES:
            raise BadRequestException("DOCX archive exceeds inspection limits")
        names = set()
        main_type = False
        for part in parts:
            name = part.filename
            lowered = name.casefold()
            segments = name.rstrip("/").split("/")
            if (not name or "\\" in name or ":" in name or name.startswith("/")
                    or any(segment in {"", ".", ".."} for segment in segments)
                    or any(unicodedata.category(c) in {"Cc", "Cs"} for c in name)
                    or lowered in names or stat.S_ISLNK(part.external_attr >> 16)):
                raise BadRequestException("Unsafe or duplicate DOCX archive path")
            names.add(lowered)
            if part.flag_bits & 1 or part.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                raise BadRequestException("Unsupported DOCX archive encoding")
            if part.file_size > 1024 * 1024 and part.file_size > max(1, part.compress_size) * 250:
                raise BadRequestException("DOCX archive compression ratio exceeds limit")
            if (lowered.endswith(_ACTIVE_SUFFIXES)
                    or any(s in lowered for s in ("vbaproject", "/embeddings/", "/activex/"))):
                raise BadRequestException("Active DOCX content is not supported")
            if part.is_dir():
                continue
            # Read each bounded member to detect malformed data/CRC errors.
            data = archive.read(part)
            if lowered.endswith((".xml", ".rels")):
                root = _parse_xml(data)
                if lowered == "[content_types].xml":
                    for item in root:
                        content_type = item.get("ContentType", "")
                        if any(v in content_type.lower() for v in ("macroenabled", "activex", "oleobject", "vbaproject")):
                            raise BadRequestException("Active DOCX content is not supported")
                        if item.get("PartName") == "/word/document.xml" and content_type == _DOCX_MAIN:
                            main_type = True
                if lowered.endswith(".rels"):
                    for rel in root.iter(_REL_NS + "Relationship"):
                        kind = rel.get("Type", "").lower()
                        target = rel.get("Target", "")
                        mode = rel.get("TargetMode", "Internal")
                        if any(kind.endswith("/" + x) for x in ("oleobject", "package", "afchunk", "attachedtemplate", "control", "vbaproject")):
                            raise BadRequestException("Active DOCX relationship is not supported")
                        if mode != "Internal" or urlsplit(target).scheme or target.startswith("//"):
                            if (mode != "External" or not kind.endswith("/hyperlink")
                                    or urlsplit(target).scheme.lower() not in {"http", "https", "mailto"}):
                                raise BadRequestException("Unsafe external DOCX relationship")
                if any(etree.QName(node).localname in {"altChunk", "object", "control"}
                       for node in root.iter() if isinstance(node.tag, str)):
                    raise BadRequestException("Active DOCX element is not supported")
        if not main_type or not {"[content_types].xml", "_rels/.rels", "word/document.xml"} <= names:
            raise BadRequestException("Invalid DOCX package structure")


def validate_document(content: bytes, extension: str, *, max_bytes: int = MAX_DOCUMENT_BYTES) -> None:
    validate_size(content, max_bytes)
    try:
        if extension == "pdf":
            _validate_pdf(content)
        elif extension == "docx":
            _validate_docx(content)
        elif extension == "txt":
            text = content.decode("utf-8-sig")
            if not text.strip() or any(unicodedata.category(c) == "Cc" and c not in "\t\r\n" for c in text):
                raise BadRequestException("Invalid text document")
        else:
            raise BadRequestException("Unsupported document format")
    except BadRequestException:
        raise
    except (ValueError, RuntimeError, TypeError, OSError, KeyError, OverflowError,
            zipfile.BadZipFile, etree.XMLSyntaxError):
        raise BadRequestException("Invalid or unreadable document") from None
