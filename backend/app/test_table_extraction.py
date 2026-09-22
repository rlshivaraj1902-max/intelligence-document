from pathlib import Path
import sys
from unittest.mock import Mock, patch

from app.services.table_extraction_service import (
    extract_tables_for_document,
    normalize_table,
)


def test_normalize_table_preserves_headers_and_normalizes_rows():
    table = normalize_table(
        [
            [" Model ", "Accuracy", "Cost"],
            ["A", "92%"],
            ["B", "89%", "$6", "ignored"],
            [None, None, None],
        ]
    )

    assert table == {
        "headers": ["Model", "Accuracy", "Cost"],
        "rows": [["A", "92%", ""], ["B", "89%", "$6"]],
        "column_count": 3,
        "row_count": 2,
    }


def test_extract_pdf_tables_preserves_page_and_table_metadata(tmp_path):
    pdf_path = tmp_path / "tables.pdf"
    pdf_path.touch()

    page = Mock()
    page.extract_tables.return_value = [
        [["Model", "Accuracy", "Cost"], ["A", "92%", "$10"]]
    ]
    pdf = Mock()
    pdf.pages = [page]
    pdfplumber_context = Mock()
    pdfplumber_context.__enter__ = Mock(return_value=pdf)
    pdfplumber_context.__exit__ = Mock(return_value=None)

    with patch(
        "app.services.table_extraction_service.pdfplumber.open",
        return_value=pdfplumber_context,
    ):
        tables = extract_tables_for_document(pdf_path)

    assert tables == [
        {
            "page_number": 1,
            "table_number": 1,
            "headers": ["Model", "Accuracy", "Cost"],
            "rows": [["A", "92%", "$10"]],
            "row_count": 1,
            "column_count": 3,
            "text": (
                "TABLE\n"
                "Columns: Model | Accuracy | Cost\n"
                "Row 1: Model: A | Accuracy: 92% | Cost: $10"
            ),
            "modality": "table",
        }
    ]


def main():
    uploads_path = Path("uploads")
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else next(
        uploads_path.glob("*.pdf")
    )
    tables = extract_tables_for_document(pdf_path)

    print()
    print("===================================")
    print("TABLE EXTRACTION RESULTS")
    print("===================================")
    print(f"Tables found: {len(tables)}")

    for table in tables:
        print()
        print(f"Page        : {table['page_number']}")
        print(f"Table       : {table['table_number']}")
        print(f"Rows        : {table['row_count']}")
        print(f"Columns     : {table['column_count']}")
        print(f"Headers     : {table['headers']}")
        print("Content:")
        print(table["text"])

    print()
    print("===================================")


if __name__ == "__main__":
    main()