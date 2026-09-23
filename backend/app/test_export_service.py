from app.services.export_service import render_export


def test_text_export_contains_title_and_content():
    payload, media_type, filename = render_export("My answer", "A useful result.", "txt")

    assert payload.decode("utf-8") == "My answer\n\nA useful result.\n"
    assert media_type.startswith("text/plain")
    assert filename == "My-answer.txt"


def test_markdown_export_uses_title_heading():
    payload, media_type, filename = render_export("Summary", "Important facts.", "md")

    assert payload.decode("utf-8") == "# Summary\n\nImportant facts.\n"
    assert media_type.startswith("text/markdown")
    assert filename == "Summary.md"