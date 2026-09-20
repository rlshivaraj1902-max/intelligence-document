from app.services.chunking_service import create_hierarchical_chunks


def test_create_hierarchical_chunks_creates_parent_child_relationships():
    text = (
        "1. Introduction\n\n"
        + ("Extracted document content. " * 120)
        + "\n\n2. Details\n\n"
        + ("More extracted content. " * 120)
    )

    chunks = create_hierarchical_chunks(text)

    parents = [
        chunk
        for chunk in chunks
        if chunk["chunk_level"] == "parent"
    ]
    children = [
        chunk
        for chunk in chunks
        if chunk["chunk_level"] == "child"
    ]
    parent_indexes = {
        chunk["chunk_index"]
        for chunk in parents
    }

    assert parents
    assert children
    assert {chunk["section_title"] for chunk in parents} == {
        "1. Introduction",
        "2. Details",
    }
    assert all(
        child["parent_chunk_index"] in parent_indexes
        for child in children
    )
    assert all(
        chunk["chunking_strategy"] == "hierarchical_semantic"
        for chunk in chunks
    )
    assert all(
        chunk["section_title"] in chunk["embedding_text"]
        for chunk in chunks
    )
