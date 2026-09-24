from io import BytesIO
import os
from pathlib import Path
import shutil
from typing import Any

import pymupdf
import pytesseract
from PIL import Image

# =========================================================
# TESSERACT CONFIGURATION
# =========================================================

# If Tesseract is already available in PATH,
# leave this as None.
# If Windows cannot find Tesseract, set this to
# your actual installation path, for example:
#
# TESSERACT_PATH = (
#     r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# )

_configured_tesseract_path = os.getenv("TESSERACT_PATH")
_common_tesseract_paths = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)

TESSERACT_PATH = (
    _configured_tesseract_path
    or shutil.which("tesseract")
    or next(
        (
            str(path)
            for path in _common_tesseract_paths
            if path.is_file()
        ),
        None,
    )
)

if TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# =========================================================
# OCR SETTINGS
# =========================================================

OCR_LANGUAGE = "eng"
MIN_TEXT_CHARACTERS = 20
OCR_DPI = 200


# =========================================================
# PDF PAGE → IMAGE
# =========================================================

def render_page_to_image(
    page: pymupdf.Page,
    dpi: int = OCR_DPI,
) -> Image.Image:
    """Render a PDF page into a PIL image for OCR."""

    zoom = dpi / 72
    matrix = pymupdf.Matrix(zoom, zoom)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    image_bytes = pixmap.tobytes("png")
    return Image.open(BytesIO(image_bytes))


# =========================================================
# OCR SINGLE IMAGE
# =========================================================

def perform_ocr(
    image: Image.Image,
    language: str = OCR_LANGUAGE,
) -> str:
    """Run Tesseract OCR on an image."""

    text = pytesseract.image_to_string(image, lang=language)
    return text.strip()


# =========================================================
# CHECK WHETHER NORMAL TEXT IS USEFUL
# =========================================================

def has_useful_text(
    text: str,
    minimum_characters: int = MIN_TEXT_CHARACTERS,
) -> bool:
    """Determine whether normal PDF text extraction produced enough useful text."""

    if not text:
        return False

    cleaned_text = " ".join(text.split())
    return len(cleaned_text) >= minimum_characters


# =========================================================
# PROCESS SINGLE PDF PAGE
# =========================================================

def process_pdf_page(
    page: pymupdf.Page,
    page_number: int,
) -> dict[str, Any]:
    """Extract text from one PDF page using native text, then OCR fallback if needed."""

    extracted_text = page.get_text("text").strip()

    if has_useful_text(extracted_text):
        return {
            "unit_number": page_number,
            "unit_type": "page",
            "text": extracted_text,
            "extraction_method": "native_text",
            "ocr_used": False,
        }

    image = render_page_to_image(page)
    ocr_text = perform_ocr(image)

    return {
        "unit_number": page_number,
        "unit_type": "page",
        "text": ocr_text,
        "extraction_method": "ocr",
        "ocr_used": True,
    }


# =========================================================
# PROCESS COMPLETE PDF
# =========================================================

def extract_pdf_with_ocr(
    file_path: Path,
) -> list[dict[str, Any]]:
    """Extract text from every PDF page using OCR fallback when needed."""

    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if file_path.suffix.lower() != ".pdf":
        raise ValueError("OCR processing currently supports PDF files only.")

    document = pymupdf.open(file_path)
    units: list[dict[str, Any]] = []

    try:
        for page_number, page in enumerate(document, start=1):
            unit = process_pdf_page(page=page, page_number=page_number)

            if unit["text"]:
                units.append(unit)
    finally:
        document.close()

    return units


# =========================================================
# OCR SUMMARY
# =========================================================

def get_ocr_summary(
    units: list[dict[str, Any]],
) -> dict[str, int]:
    """Return statistics about native extraction and OCR usage."""

    total_pages = len(units)
    ocr_pages = sum(1 for unit in units if unit.get("ocr_used") is True)
    native_pages = sum(1 for unit in units if unit.get("ocr_used") is False)

    return {
        "total_pages": total_pages,
        "native_text_pages": native_pages,
        "ocr_pages": ocr_pages,
    }
