from pathlib import Path
import fitz
from docx import Document
from pptx import Presentation


def extract_text_from_pdf(file_path: Path) -> str:
    text = []

    document = fitz.open(file_path)

    for page in document:
        page_text = page.get_text()

        if page_text.strip():
            text.append(page_text)

    document.close()

    return "\n".join(text)


def extract_text_from_docx(file_path: Path) -> str:
    document = Document(file_path)

    text = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            text.append(paragraph.text)

    return "\n".join(text)


def extract_text_from_pptx(file_path: Path) -> str:
    presentation = Presentation(file_path)

    text = []

    for slide_number, slide in enumerate(
        presentation.slides,
        start=1
    ):
        text.append(f"Slide {slide_number}")

        for shape in slide.shapes:
            if hasattr(shape, "text"):
                if shape.text.strip():
                    text.append(shape.text)

    return "\n".join(text)


def extract_text_from_txt(file_path: Path) -> str:
    return file_path.read_text(
        encoding="utf-8",
        errors="ignore",
    )


def extract_text(file_path: Path) -> str:
    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return extract_text_from_pdf(file_path)

    if extension == ".docx":
        return extract_text_from_docx(file_path)

    if extension == ".pptx":
        return extract_text_from_pptx(file_path)

    if extension == ".txt":
        return extract_text_from_txt(file_path)

    raise ValueError(
        f"Unsupported document format: {extension}"
    )