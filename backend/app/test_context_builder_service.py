from app.services.context_builder_service import build_context


def test_build_context_filters_duplicates_and_limits_sources():
    chunks = [
        {
            "chunk_id": 1,
            "document_id": 10,
            "filename": "guide.pdf",
            "page_number": 2,
            "section_title": "Overview",
            "chunk_level": "child",
            "chunk_text": "Pgvector stores embeddings for similarity search.",
        },
        {
            "chunk_id": 1,
            "document_id": 10,
            "filename": "guide.pdf",
            "page_number": 2,
            "section_title": "Overview",
            "chunk_level": "child",
            "chunk_text": "Pgvector stores embeddings for similarity search.",
        },
        {
            "chunk_id": 2,
            "document_id": 10,
            "filename": "guide.pdf",
            "page_number": 3,
            "section_title": "Overview",
            "chunk_level": "child",
            "chunk_text": "It integrates with PostgreSQL and supports vector indexing.",
        },
    ]

    result = build_context(chunks, max_sources=2, max_context_characters=5000)

    assert result["source_count"] == 2
    assert result["sources"][0]["chunk_id"] == 1
    assert "Pgvector stores embeddings for similarity search." in result["context"]
    assert "Source 1" in result["context"]


def test_build_context_rejects_invalid_limits():
    try:
        build_context([], max_sources=0)
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "max_sources" in str(exc)
