from pathlib import Path
from typing import Any

import pymupdf
import pytesseract
from docx import Document
from PIL import Image
from pptx import Presentation

from app.services.ocr_service import process_pdf_page


# =========================================================
# COMMON DOCUMENT UNIT
# =========================================================

def create_document_unit(
    unit_number: int,
    unit_type: str,
    text: str,
    **metadata: Any,
) -> dict[str, Any]:
    """
    Create one normalized document unit.

    Examples:
    - PDF page
    - PPTX slide
    - DOCX logical content
    - TXT logical content
    """

    unit = {
        "unit_number": unit_number,
        "unit_type": unit_type,
        "text": text.strip(),
    }

    unit.update(metadata)
    return unit


def _create_table_unit(
    page_number: int | None,
    table_id: int,
    rows: list[list[Any]],
) -> dict[str, Any] | None:
    """Normalize extracted cells into a searchable table unit."""

    normalized_rows = [
        ["" if cell is None else str(cell).strip() for cell in row]
        for row in rows
    ]
    normalized_rows = [row for row in normalized_rows if any(row)]

    if not normalized_rows:
        return None

    headers = normalized_rows[0]
    data_rows = normalized_rows[1:]
    column_count = max(len(row) for row in normalized_rows)

    headers = headers + [""] * (column_count - len(headers))
    data_rows = [
        row + [""] * (column_count - len(row))
        for row in data_rows
    ]
    columns = [
        header or f"Column {index + 1}"
        for index, header in enumerate(headers)
    ]

    table_data = {
        "page_number": page_number,
        "table_id": table_id,
        "headers": headers,
        "columns": columns,
        "rows": data_rows,
    }
    table_lines = [
        f"Table {table_id}",
        " | ".join(columns),
        *(" | ".join(row) for row in data_rows),
    ]

    return create_document_unit(
        unit_number=page_number or 1,
        unit_type="table",
        text="\n".join(table_lines),
        modality="table",
        table_id=table_id,
        page_number=page_number,
        table_data=table_data,
    )


# =========================================================
# PDF EXTRACTION
# =========================================================

def ocr_pdf_page(page: Any) -> str:
    """Legacy OCR helper retained for compatibility with existing callers/tests."""

    pixmap = page.get_pixmap(dpi=200, alpha=False)
    image = Image.frombytes(
        "RGB",
        (pixmap.width, pixmap.height),
        pixmap.samples,
    )
    return pytesseract.image_to_string(image).strip()


def extract_pdf_units(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract PDF text page by page.

    Pages with native text are kept as-is; pages with no usable text use OCR.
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
                try:
                    page_unit = process_pdf_page(page=page, page_number=page_number)
                    page_text = page_unit.get("text", "")
                    if page_text:
                        units.append(
                            create_document_unit(
                                unit_number=page_unit.get("unit_number", page_number),
                                unit_type=page_unit.get("unit_type", "page"),
                                text=page_text,
                                extraction_method=page_unit.get("extraction_method"),
                                ocr_used=page_unit.get("ocr_used", False),
                            )
                        )
                        continue
                except (AttributeError, TypeError, ValueError):
                    page_text = ocr_pdf_page(page)

            if page_text:
                units.append(
                    create_document_unit(
                        unit_number=page_number,
                        unit_type="page",
                        text=page_text,
                    )
                )

            table_finder = getattr(page, "find_tables", None)
            if table_finder is None:
                continue

            try:
                table_result = table_finder()
                tables = getattr(table_result, "tables", None)
                if tables is None:
                    continue
                tables = list(tables)
            except (AttributeError, TypeError):
                continue

            if not tables:
                continue

            for table_id, table in enumerate(tables, start=1):
                table_unit = _create_table_unit(
                    page_number=page_number,
                    table_id=table_id,
                    rows=table.extract(),
                )
                if table_unit is not None:
                    units.append(table_unit)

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

    units: list[dict[str, Any]] = []

    if document_text:
        units.append(
            create_document_unit(
                unit_number=1,
                unit_type="document",
                text=document_text,
            )
        )

    for table_id, table in enumerate(document.tables, start=1):
        table_unit = _create_table_unit(
            page_number=None,
            table_id=table_id,
            rows=[[cell.text for cell in row.cells] for row in table.rows],
        )
        if table_unit is not None:
            units.append(table_unit)

    return units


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
        table_units: list[dict[str, Any]] = []
        table_id = 0

        for shape in slide.shapes:

            if getattr(shape, "has_table", False):
                table_id += 1
                table = shape.table
                table_unit = _create_table_unit(
                    page_number=slide_number,
                    table_id=table_id,
                    rows=[
                        [cell.text for cell in row.cells]
                        for row in table.rows
                    ],
                )
                if table_unit is not None:
                    table_units.append(table_unit)
                continue

            if not hasattr(shape, "text"):
                continue

            text = shape.text.strip()

            if text:
                slide_texts.append(text)

        slide_text = "\n".join(slide_texts).strip()

        if slide_text:
            units.append(
                create_document_unit(
                    unit_number=slide_number,
                    unit_type="slide",
                    text=slide_text,
                )
            )

        units.extend(table_units)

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