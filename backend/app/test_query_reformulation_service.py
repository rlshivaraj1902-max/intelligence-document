from types import SimpleNamespace

from app.services import query_reformulation_service as service


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


def test_reformulate_query_uses_conversation_history(monkeypatch):
    models = FakeModels(SimpleNamespace(text="What are the limitations of the embedding architecture?"))
    monkeypatch.setattr(
        service,
        "get_gemini_client",
        lambda: SimpleNamespace(models=models),
    )

    result = service.reformulate_query(
        "What are its limitations?",
        "USER:\nExplain the embedding architecture.\n\nASSISTANT:\nIt uses a dual encoder.",
    )

    assert result == "What are the limitations of the embedding architecture?"
    assert len(models.calls) == 1
    assert "Explain the embedding architecture." in models.calls[0]["contents"]
    assert "What are its limitations?" in models.calls[0]["contents"]


def test_reformulate_query_falls_back_when_gemini_fails(monkeypatch):
    models = FakeModels(error=RuntimeError("temporary failure"))
    monkeypatch.setattr(
        service,
        "get_gemini_client",
        lambda: SimpleNamespace(models=models),
    )

    result = service.reformulate_query(
        "What are its limitations?",
        "USER:\nExplain the embedding architecture.",
    )

    assert result == "What are its limitations?"