"""Focused offline document admission regression checks."""
import io
import unittest
import zipfile

import pymupdf
from docx import Document

from app.core.exceptions import BadRequestException
from app.guardrails.input.document_upload_guard import validate_document, validate_filename
from app.services.resume_extraction_service import extract_resume


def docx_bytes():
    output = io.BytesIO()
    document = Document()
    document.add_paragraph("Python developer")
    document.save(output)
    return output.getvalue()


def pdf_bytes(active=False):
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), "Python developer")
        if active:
            document.xref_set_key(document.pdf_catalog(), "OpenAction", "<</S/JavaScript/JS(test)>>")
        return document.tobytes()


class DocumentUploadTests(unittest.TestCase):
    def test_valid_documents_and_extraction(self):
        for extension, data in (("pdf", pdf_bytes()), ("docx", docx_bytes())):
            validate_document(data, extension)
            self.assertIn("Python developer", extract_resume(data, extension))
        validate_document("தமிழ்".encode(), "txt")
        self.assertEqual(validate_filename("Resume.PDF", {"pdf"}, "application/pdf"),
                         ("Resume.PDF", "pdf"))

    def test_reject_invalid_metadata_and_content(self):
        for name in ("../resume.pdf", "C:resume.pdf", "CON.pdf", "a\u202e.pdf", "a.pdf "):
            with self.subTest(name=name), self.assertRaises(BadRequestException):
                validate_filename(name, {"pdf"})
        with self.assertRaises(BadRequestException):
            validate_filename("resume.pdf", {"pdf"}, "image/png")
        for data, ext in ((b"", "pdf"), (b"%PDF-invalid", "pdf"),
                          (pdf_bytes(), "docx"), (b"a\x00b", "txt"),
                          (pdf_bytes(True), "pdf")):
            with self.subTest(ext=ext), self.assertRaises(BadRequestException):
                validate_document(data, ext)
        with self.assertRaises(BadRequestException):
            validate_document(b"abc", "txt", max_bytes=2)

    def test_reject_unsafe_docx_parts(self):
        for name, data in (("../bad.xml", b"<x/>"),
                           ("word/embeddings/object.bin", b"bad"),
                           ("word/unsafe.xml", b"<!DOCTYPE x [<!ENTITY a 'bad'>]><x>&a;</x>"),
                           ("word/_rels/unsafe.xml.rels",
                            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="x" Type="http://example.com/image" Target="https://example.com/a" TargetMode="External"/></Relationships>')):
            output = io.BytesIO(docx_bytes())
            with zipfile.ZipFile(output, "a") as archive:
                archive.writestr(name, data)
            with self.subTest(name=name), self.assertRaises(BadRequestException):
                validate_document(output.getvalue(), "docx")
