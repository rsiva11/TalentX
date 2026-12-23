"""Three original, selectable single-column corporate resume layouts."""
import io
 
import pymupdf
from docx import Document
from docx.shared import Inches, Pt, RGBColor

from app.core.exceptions import BadRequestException
from app.schemas.resume_builder_schema import ResumeBuilderContent, TemplateId

TEMPLATES = {
    "corporate_classic": ("Corporate Classic", "Conservative, clean section headers", "General corporate and management roles"),
    "modern_professional": ("Modern Professional", "Clean hierarchy and restrained accent", "Professional and consulting roles"),
    "technical_impact": ("Technical Impact", "Skills and measurable project emphasis", "Engineering, data and product roles"),
}


def _sections(data: ResumeBuilderContent):
    yield "SUMMARY", [data.summary] if data.summary else []
    yield "SKILLS", [", ".join(data.skills)] if data.skills else []
    experience = []
    for item in data.experience:
        experience.append(f"{item.role} | {item.company} | {item.dates}")
        experience.extend("• " + bullet for bullet in item.bullets)
    yield "EXPERIENCE", experience
    education = [f"{item.degree} | {item.institution} | {item.dates}" for item in data.education]
    yield "EDUCATION", education
    project = []
    for item in data.projects:
        project.extend([item.title, item.details])
    yield "PROJECTS", project


def render_docx(data: ResumeBuilderContent, template_id: TemplateId) -> bytes:
    if template_id not in TEMPLATES:
        raise BadRequestException("Unknown resume template")
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri" if template_id != "corporate_classic" else "Arial"
    style.font.size = Pt(10 if template_id == "technical_impact" else 11)
    section = doc.sections[0]
    section.top_margin = section.bottom_margin = Inches(0.65)
    section.left_margin = section.right_margin = Inches(0.75)
    name = doc.add_paragraph()
    name.style = "Title"
    name.add_run(data.full_name)
    contact = " | ".join(x for x in [str(data.email), data.phone, data.location, data.linkedin] if x)
    doc.add_paragraph(contact)
    for heading, lines in _sections(data):
        if not lines:
            continue
        p = doc.add_paragraph()
        p.style = "Heading 2"
        p.add_run(heading if template_id != "modern_professional" else heading.title())
        for line in lines:
            doc.add_paragraph(line)
    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def render_pdf(data: ResumeBuilderContent, template_id: TemplateId) -> bytes:
    if template_id not in TEMPLATES:
        raise BadRequestException("Unknown resume template")
    # Text-based PDF, one column, no images or complex tables.
    lines = [data.full_name, " | ".join(x for x in [
        str(data.email), data.phone, data.location, data.linkedin] if x), ""]
    for heading, entries in _sections(data):
        if entries:
            lines.extend([heading if template_id != "modern_professional" else heading.title(), *entries, ""])
    doc = pymupdf.open()
    page = doc.new_page()
    y = 42
    for ix, line in enumerate(lines):
        size = 16 if ix == 0 else (10 if line.isupper() and line in
               {"SUMMARY", "SKILLS", "EXPERIENCE", "EDUCATION", "PROJECTS"} else 9)
        if y > page.rect.height - 55:
            page = doc.new_page()
            y = 42
        # Wrap long lines using PDF's supported textbox writer.
        max_chars = 100 if size <= 10 else 58
        chunks = [line[i:i + max_chars] for i in range(0, len(line), max_chars)] or [""]
        for chunk in chunks:
            if y > page.rect.height - 55:
                page = doc.new_page()
                y = 42
            page.insert_text((48, y), chunk, fontsize=size, fontname="helv")
            y += 16 if size == 16 else 13
    output = doc.tobytes()
    doc.close()
    return output
