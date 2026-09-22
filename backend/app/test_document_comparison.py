from app.services import document_comparison_service as comparison_service


def test_prepare_document_comparison_returns_empty_payload_when_no_results(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "search_multiple_documents",
        lambda **kwargs: [],
    )

    payload = comparison_service.prepare_document_comparison(
        db=None,
        question="Compare the documents",
        document_ids=[1, 2],
        top_k=5,
    )

    assert payload["question"] == "Compare the documents"
    assert payload["answer"] == "No relevant information was found in the selected documents."
    assert payload["context"] == ""
    assert payload["sources"] == []
    assert payload["documents"] == []
    assert payload["results"] == []
