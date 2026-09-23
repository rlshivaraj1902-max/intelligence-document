from io import BytesIO
from re import sub


SUPPORTED_FORMATS = {"pdf", "docx", "txt", "md"}


def _safe_filename(title: str, file_format: str) -> str:
    name = sub(r"[^A-Za-z0-9._-]+", "-", title.strip()).strip(".-") or "export"
    return f"{name}.{file_format}"


def _render_pdf(title: str, content: str) -> bytes:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from xml.sax.saxutils import escape

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=LETTER,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(title), styles["Title"]), Spacer(1, 0.2 * inch)]
    for paragraph in content.split("\n"):
        text = escape(paragraph) or "&nbsp;"
        story.append(Paragraph(text, styles["BodyText"]))
        story.append(Spacer(1, 0.08 * inch))
    document.build(story)
    return output.getvalue()


def _render_docx(title: str, content: str) -> bytes:
    from docx import Document

    document = Document()
    document.add_heading(title, level=1)
    for paragraph in content.split("\n"):
        document.add_paragraph(paragraph)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def render_export(title: str, content: str, file_format: str) -> tuple[bytes, str, str]:
    normalized_format = file_format.casefold().lstrip(".")
    if normalized_format not in SUPPORTED_FORMATS:
        raise ValueError("Format must be one of: pdf, docx, txt, md.")
    if not content.strip():
        raise ValueError("Export content cannot be empty.")

    if normalized_format == "pdf":
        payload = _render_pdf(title, content)
        media_type = "application/pdf"
    elif normalized_format == "docx":
        payload = _render_docx(title, content)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif normalized_format == "md":
        payload = f"# {title.strip()}\n\n{content.strip()}\n".encode("utf-8")
        media_type = "text/markdown; charset=utf-8"
    else:
        payload = f"{title.strip()}\n\n{content.strip()}\n".encode("utf-8")
        media_type = "text/plain; charset=utf-8"

    return payload, media_type, _safe_filename(title, normalized_format)