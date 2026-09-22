from pathlib import Path
from typing import Any

import pdfplumber


def clean_cell(value: Any) -> str:
    """Convert a table cell into clean text."""

    if value is None:
        return ""

    return str(value).strip()


def normalize_table(
    raw_table: list[list[Any]],
) -> dict[str, Any] | None:
    """Convert a raw PDF table into headers and normalized rows."""

    if not raw_table:
        return None

    cleaned_rows: list[list[str]] = []

    for row in raw_table:
        if not row:
            continue

        cleaned_row = [clean_cell(cell) for cell in row]

        if not any(cleaned_row):
            continue

        cleaned_rows.append(cleaned_row)

    if not cleaned_rows:
        return None

    headers = cleaned_rows[0]
    data_rows = cleaned_rows[1:]
    normalized_rows: list[list[str]] = []

    for row in data_rows:
        if len(row) < len(headers):
            row = row + ["" for _ in range(len(headers) - len(row))]
        elif len(row) > len(headers):
            row = row[:len(headers)]

        normalized_rows.append(row)

    return {
        "headers": headers,
        "rows": normalized_rows,
        "column_count": len(headers),
        "row_count": len(normalized_rows),
    }


def table_to_text(table: dict[str, Any]) -> str:
    """Convert a structured table into retrieval-friendly text."""

    headers = table["headers"]
    rows = table["rows"]
    lines = ["TABLE", "Columns: " + " | ".join(headers)]

    for row_number, row in enumerate(rows, start=1):
        values = [
            f"{header}: {value}"
            for header, value in zip(headers, row)
        ]
        lines.append(f"Row {row_number}: " + " | ".join(values))

    return "\n".join(lines)


def extract_pdf_tables(file_path: Path) -> list[dict[str, Any]]:
    """Extract structured tables from every page of a PDF."""

    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if file_path.suffix.lower() != ".pdf":
        raise ValueError("Table extraction currently supports PDF files only.")

    extracted_tables: list[dict[str, Any]] = []

    with pdfplumber.open(file_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            raw_tables = page.extract_tables()

            if not raw_tables:
                continue

            for table_number, raw_table in enumerate(raw_tables, start=1):
                normalized_table = normalize_table(raw_table)

                if normalized_table is None:
                    continue

                extracted_tables.append(
                    {
                        "page_number": page_number,
                        "table_number": table_number,
                        "headers": normalized_table["headers"],
                        "rows": normalized_table["rows"],
                        "row_count": normalized_table["row_count"],
                        "column_count": normalized_table["column_count"],
                        "text": table_to_text(normalized_table),
                        "modality": "table",
                    }
                )

    return extracted_tables


def extract_tables_for_document(file_path: Path) -> list[dict[str, Any]]:
    """Extract tables from supported document formats."""

    if file_path.suffix.lower() == ".pdf":
        return extract_pdf_tables(file_path)

    return []