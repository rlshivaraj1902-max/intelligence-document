from pathlib import Path
from typing import Any

import pymupdf
from docx import Document
from pptx import Presentation


# =========================================================
# COMMON DOCUMENT UNIT
# =========================================================

def create_document_unit(
    unit_number: int,
    unit_type: str,
    text: str,
) -> dict[str, Any]:
    """
    Create one normalized document unit.

    Examples:
    - PDF page
    - PPTX slide
    - DOCX logical content
    - TXT logical content
    """

    return {
        "unit_number": unit_number,
        "unit_type": unit_type,
        "text": text.strip(),
    }


# =========================================================
# PDF EXTRACTION
# =========================================================

def extract_pdf_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract PDF text page by page.

    Each PDF page becomes one document unit.
    """

    document = pymupdf.open(file_path)

    units: list[dict[str, Any]] = []

    try:
        for page_number, page in enumerate(
            document,
            start=1,
        ):
            page_text = page.get_text("text").strip()

            if not page_text:
                continue

            units.append(
                create_document_unit(
                    unit_number=page_number,
                    unit_type="page",
                    text=page_text,
                )
            )

    finally:
        document.close()

    return units


# =========================================================
# DOCX EXTRACTION
# =========================================================

def extract_docx_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract DOCX text.

    DOCX does not reliably expose physical page
    boundaries through python-docx, so the current
    normalized representation treats the document
    content as one logical unit.

    Heading structure remains inside the text and
    will be detected by the hierarchical chunker.
    """

    document = Document(file_path)

    paragraphs: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    document_text = "\n\n".join(paragraphs)

    if not document_text:
        return []

    return [
        create_document_unit(
            unit_number=1,
            unit_type="document",
            text=document_text,
        )
    ]


# =========================================================
# PPTX EXTRACTION
# =========================================================

def extract_pptx_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract PPTX text slide by slide.

    Each slide becomes one document unit.
    """

    presentation = Presentation(file_path)

    units: list[dict[str, Any]] = []

    for slide_number, slide in enumerate(
        presentation.slides,
        start=1,
    ):
        slide_texts: list[str] = []

        for shape in slide.shapes:

            if not hasattr(shape, "text"):
                continue

            text = shape.text.strip()

            if text:
                slide_texts.append(text)

        slide_text = "\n".join(slide_texts).strip()

        if not slide_text:
            continue

        units.append(
            create_document_unit(
                unit_number=slide_number,
                unit_type="slide",
                text=slide_text,
            )
        )

    return units


# =========================================================
# TXT EXTRACTION
# =========================================================

def extract_txt_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract TXT content as one logical document unit.

    TXT files have no native page information.
    """

    text = file_path.read_text(
        encoding="utf-8",
        errors="ignore",
    ).strip()

    if not text:
        return []

    return [
        create_document_unit(
            unit_number=1,
            unit_type="document",
            text=text,
        )
    ]


# =========================================================
# EXTRACT DOCUMENT UNITS
# =========================================================

def extract_document_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract any supported document into a common
    normalized document-unit representation.
    """

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf_units(file_path)

    if extension == ".docx":
        return extract_docx_units(file_path)

    if extension == ".pptx":
        return extract_pptx_units(file_path)

    if extension == ".txt":
        return extract_txt_units(file_path)

    raise ValueError(
        f"Unsupported file type: {extension}"
    )


# =========================================================
# LEGACY TEXT EXTRACTION
# =========================================================

def extract_text(
    file_path: Path,
) -> str:
    """
    Compatibility helper.

    Returns all extracted document-unit text
    as one string.

    The upload pipeline will eventually use
    extract_document_units() directly so that
    page/slide metadata is preserved.
    """

    units = extract_document_units(file_path)

    return "\n\n".join(
        unit["text"]
        for unit in units
        if unit["text"]
    )