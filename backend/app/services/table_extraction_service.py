from pathlib import Path
from typing import Any

import pdfplumber


def clean_cell(value: Any) -> str:
    """
    Convert a table cell into clean text.
    """

    if value is None:
        return ""

    text = str(value)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = " ".join(
        text.split()
    )

    return text.strip()


def normalize_table(
    table: list[list[Any]],
) -> dict[str, Any] | None:
    """
    Normalize one extracted PDF table.

    First row is treated as the header.
    Remaining rows become table rows.
    """

    if not table:
        return None

    cleaned_rows: list[list[str]] = []

    for row in table:

        if not row:
            continue

        cleaned_row = [
            clean_cell(cell)
            for cell in row
        ]

        if any(cleaned_row):
            cleaned_rows.append(
                cleaned_row
            )

    if not cleaned_rows:
        return None

    headers = cleaned_rows[0]

    column_count = max(
        len(row)
        for row in cleaned_rows
    )

    while len(headers) < column_count:
        headers.append(
            f"Column {len(headers) + 1}"
        )

    headers = [
        header
        if header
        else f"Column {index + 1}"
        for index, header in enumerate(headers)
    ]

    rows: list[list[str]] = []

    for row in cleaned_rows[1:]:

        normalized_row = list(row)

        while len(normalized_row) < column_count:
            normalized_row.append("")

        normalized_row = normalized_row[
            :column_count
        ]

        rows.append(
            normalized_row
        )

    return {
        "headers": headers,
        "rows": rows,
        "row_count": len(rows),
        "column_count": column_count,
    }


def table_to_text(
    table_data: dict[str, Any],
) -> str:
    """
    Convert structured table data into
    retrieval-friendly text.
    """

    headers = table_data.get(
        "headers",
        [],
    )

    rows = table_data.get(
        "rows",
        [],
    )

    lines: list[str] = []

    lines.append("TABLE")

    if headers:
        lines.append(
            "Columns: "
            + " | ".join(headers)
        )

    for row_index, row in enumerate(
        rows,
        start=1,
    ):

        values: list[str] = []

        for column_index, value in enumerate(
            row
        ):

            if column_index < len(headers):
                column_name = headers[
                    column_index
                ]
            else:
                column_name = (
                    f"Column {column_index + 1}"
                )

            values.append(
                f"{column_name}: {value}"
            )

        lines.append(
            f"Row {row_index}: "
            + " | ".join(values)
        )

    return "\n".join(
        lines
    ).strip()


def extract_pdf_tables(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Extract all tables from a PDF.

    Each table retains:
    - page number
    - table number
    - headers
    - rows
    - row count
    - column count
    - retrieval-friendly text
    """

    extracted_tables: list[
        dict[str, Any]
    ] = []

    with pdfplumber.open(
        file_path
    ) as pdf:

        for page_number, page in enumerate(
            pdf.pages,
            start=1,
        ):

            try:
                tables = page.extract_tables()

            except Exception:
                tables = []

            for table_number, table in enumerate(
                tables,
                start=1,
            ):

                normalized = normalize_table(
                    table
                )

                if normalized is None:
                    continue

                table_text = table_to_text(
                    normalized
                )

                extracted_tables.append(
                    {
                        "page_number": page_number,
                        "table_number": table_number,
                        "headers": normalized[
                            "headers"
                        ],
                        "rows": normalized[
                            "rows"
                        ],
                        "row_count": normalized[
                            "row_count"
                        ],
                        "column_count": normalized[
                            "column_count"
                        ],
                        "text": table_text,
                        "modality": "table",
                    }
                )

    return extracted_tables


def extract_tables_for_document(
    file_path: Path,
) -> list[dict[str, Any]]:
    """
    Public helper used by the document pipeline.
    """

    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if file_path.suffix.lower() != ".pdf":
        return []

    return extract_pdf_tables(
        file_path
    )