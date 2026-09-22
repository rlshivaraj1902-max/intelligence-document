from unittest.mock import Mock, patch

from app.services.document_processor import extract_pdf_units


def test_pdf_uses_text_layer_without_ocr(tmp_path):
    page = Mock()
    page.get_text.return_value = "Selectable text"
    document = Mock()
    document.__iter__ = Mock(return_value=iter([page]))

    with patch(
        "app.services.document_processor.pymupdf.open",
        return_value=document,
    ) as open_pdf, patch(
        "app.services.document_processor.ocr_pdf_page",
    ) as ocr_page:
        units = extract_pdf_units(tmp_path / "document.pdf")

    open_pdf.assert_called_once()
    ocr_page.assert_not_called()
    assert units == [
        {
            "unit_number": 1,
            "unit_type": "page",
            "text": "Selectable text",
        }
    ]


def test_pdf_uses_ocr_for_pages_without_text_and_preserves_page_number(tmp_path):
    text_page = Mock()
    text_page.get_text.return_value = ""
    scanned_page = Mock()
    scanned_page.get_text.return_value = "   "
    document = Mock()
    document.__iter__ = Mock(
        return_value=iter([text_page, scanned_page])
    )

    with patch(
        "app.services.document_processor.pymupdf.open",
        return_value=document,
    ), patch(
        "app.services.document_processor.ocr_pdf_page",
        return_value="Recognized scanned text",
    ) as ocr_page:
        units = extract_pdf_units(tmp_path / "scanned.pdf")

    assert units == [
        {
            "unit_number": 1,
            "unit_type": "page",
            "text": "Recognized scanned text",
        },
        {
            "unit_number": 2,
            "unit_type": "page",
            "text": "Recognized scanned text",
        },
    ]
    assert ocr_page.call_count == 2


def test_pdf_uses_ocr_service_when_native_text_is_too_short(tmp_path):
    page = Mock()
    page.get_text.return_value = "   "
    document = Mock()
    document.__iter__ = Mock(return_value=iter([page]))

    with patch(
        "app.services.document_processor.pymupdf.open",
        return_value=document,
    ), patch(
        "app.services.document_processor.process_pdf_page",
        return_value={
            "unit_number": 1,
            "unit_type": "page",
            "text": "Recognized scanned text",
            "extraction_method": "ocr",
            "ocr_used": True,
        },
    ) as process_page:
        units = extract_pdf_units(tmp_path / "scanned_ocr.pdf")

    process_page.assert_called_once_with(page=page, page_number=1)
    assert units == [
        {
            "unit_number": 1,
            "unit_type": "page",
            "text": "Recognized scanned text",
            "extraction_method": "ocr",
            "ocr_used": True,
        }
    ]


def test_pdf_extracts_tables_as_structured_units(tmp_path):
    page = Mock()
    page.get_text.return_value = "Report text"
    table = Mock()
    table.extract.return_value = [
        ["Model", "Accuracy", "Cost"],
        ["A", "92%", "$10"],
        ["B", "89%", "$6"],
    ]
    page.find_tables.return_value.tables = [table]
    document = Mock()
    document.__iter__ = Mock(return_value=iter([page]))

    with patch(
        "app.services.document_processor.pymupdf.open",
        return_value=document,
    ):
        units = extract_pdf_units(tmp_path / "tables.pdf")

    assert units[0]["unit_type"] == "page"
    assert units[1]["modality"] == "table"
    assert units[1]["page_number"] == 1
    assert units[1]["table_id"] == 1
    assert units[1]["table_data"] == {
        "page_number": 1,
        "table_id": 1,
        "headers": ["Model", "Accuracy", "Cost"],
        "columns": ["Model", "Accuracy", "Cost"],
        "rows": [["A", "92%", "$10"], ["B", "89%", "$6"]],
    }