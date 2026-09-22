from types import SimpleNamespace

from unittest import TestCase

from app.services.context_builder import build_retrieved_context


class FakeScalarResult:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class FakeDatabase:
    def __init__(self, parents):
        self.parents = parents

    def execute(self, _statement):
        return SimpleNamespace(
            scalars=lambda: FakeScalarResult(self.parents)
        )


def test_build_context_includes_parent_and_preserves_metadata():
    child = {
        "chunk_id": 11,
        "document_id": 3,
        "filename": "guide.pdf",
        "parent_chunk_id": 10,
        "page_number": 4,
        "section_title": "Storage",
        "chunk_text": "pgvector stores embeddings as vectors.",
        "similarity": 0.91,
    }
    parent = SimpleNamespace(
        id=10,
        document_id=3,
        parent_chunk_id=None,
        section_title="Storage",
        page_number=4,
        chunk_text=(
            "Storage overview. pgvector stores embeddings as vectors. "
            "The vectors support similarity search."
        ),
    )

    context, sources = build_retrieved_context(
        [child],
        db=FakeDatabase([parent]),
    )

    assert "pgvector stores embeddings as vectors." in context
    assert len(sources) == 2
    assert sources[0]["chunk_id"] == 11
    assert sources[0]["context_role"] == "child"
    assert sources[1]["chunk_id"] == 10
    assert sources[1]["filename"] == "guide.pdf"


def test_build_context_deduplicates_and_respects_size_limit():
    repeated_text = "This is repeated supporting information " * 4
    results = [
        {
            "chunk_id": 1,
            "document_id": 1,
            "filename": "notes.txt",
            "page_number": 1,
            "section_title": "Notes",
            "chunk_text": repeated_text,
            "similarity": 0.8,
        },
        {
            "chunk_id": 2,
            "document_id": 1,
            "filename": "notes.txt",
            "page_number": 1,
            "section_title": "Notes",
            "chunk_text": repeated_text,
            "similarity": 0.7,
        },
    ]

    context, sources = build_retrieved_context(
        results,
        max_context_chars=180,
    )

    assert len(context) <= 180
    assert len(sources) == 1


def test_build_context_rejects_invalid_size():
    with TestCase().assertRaisesRegex(ValueError, "max_context_chars"):
        build_retrieved_context([], max_context_chars=0)