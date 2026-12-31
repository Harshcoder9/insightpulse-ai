import pytest
from fastapi import HTTPException

import api
from Video_Project.vector_store import get_retriever


class FakeVectorStore:
    def as_retriever(self, **kwargs):
        self.kwargs = kwargs
        return self


def test_recommendation_retriever_is_scoped_to_the_source_interview():
    vector_store = FakeVectorStore()

    get_retriever(vector_store, "Acme", interview_id="int-1")

    assert vector_store.kwargs["search_kwargs"] == {
        "k": 4,
        "filter": {
            "$and": [
                {"company_id": "Acme"},
                {"interview_id": "int-1"},
            ]
        },
    }


def test_recommendation_endpoint_returns_cached_suggestion(monkeypatch):
    monkeypatch.setattr(
        api,
        "get_insight_for_recommendation",
        lambda _: {"recommendation": "Simplify setup."},
    )
    monkeypatch.setattr(
        api,
        "generate_recommendation",
        lambda *args: pytest.fail("Cached suggestion should not be regenerated"),
    )

    assert api.insight_recommendation(4) == {
        "recommendation": "Simplify setup.",
    }


def test_recommendation_endpoint_generates_and_saves_suggestion(monkeypatch):
    insight = {
        "company_id": "Acme",
        "interview_id": "int-1",
        "category": "pain_point",
        "insight": "The setup is confusing.",
        "evidence": "I had trouble setting it up.",
        "recommendation": None,
    }
    generated = []
    saved = []
    monkeypatch.setattr(api, "get_insight_for_recommendation", lambda _: insight)
    monkeypatch.setattr(
        api,
        "generate_recommendation",
        lambda *args: generated.append(args) or "Test a simpler setup flow.",
    )
    monkeypatch.setattr(
        api,
        "save_recommendation",
        lambda *args: saved.append(args) or 1,
    )

    result = api.insight_recommendation(4)

    assert result == {"recommendation": "Test a simpler setup flow."}
    assert generated == [(
        "Acme",
        "int-1",
        "pain_point",
        "The setup is confusing.",
        "I had trouble setting it up.",
    )]
    assert saved == [(4, "Test a simpler setup flow.")]


def test_recommendation_endpoint_returns_not_found_for_missing_insight(monkeypatch):
    monkeypatch.setattr(api, "get_insight_for_recommendation", lambda _: None)

    with pytest.raises(HTTPException) as error:
        api.insight_recommendation(999)

    assert error.value.status_code == 404
