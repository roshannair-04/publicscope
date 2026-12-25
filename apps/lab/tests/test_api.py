from fastapi.testclient import TestClient

from app.main import app
from app.schemas import Source
from app.services.search import WebSearchService


def test_health() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_llm_health_handles_offline_ollama(monkeypatch) -> None:
    async def unavailable(self):
        return False

    monkeypatch.setattr("app.main.OllamaClient.is_available", unavailable)
    response = TestClient(app).get("/health/llm")

    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"


def test_research_returns_normalized_sources(monkeypatch) -> None:
    async def fake_search_many(self, queries):
        query = list(queries)[0]
        return [
            Source(
                title="Example evidence",
                url="https://example.com/evidence",
                snippet="A relevant public source.",
                search_query=query,
            )
        ]

    monkeypatch.setattr(WebSearchService, "search_many", fake_search_many)

    response = TestClient(app).post(
        "/v1/research",
        json={"query": "How is Nvidia being challenged in AI chips?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "sources_retrieved"
    assert body["sources"][0]["title"] == "Example evidence"


def test_search_rejects_provider_redirect_paths() -> None:
    assert WebSearchService._normalize_url("/go/v1/redirect", "duckduckgo") is None
    assert (
        WebSearchService._normalize_url("/go/v1/redirect", "brave")
        == "https://search.brave.com/go/v1/redirect"
    )
    assert (
        WebSearchService._normalize_url("https://example.com/report", "brave")
        == "https://example.com/report"
    )


def test_google_news_description_is_cleaned() -> None:
    value = "<a href='https://example.com'>Headline</a> &amp; context"

    assert WebSearchService._clean_html(value) == "Headline & context"


def test_research_reports_no_sources_as_unavailable(monkeypatch) -> None:
    async def no_results(self, queries):
        return []

    monkeypatch.setattr(WebSearchService, "search_many", no_results)
    response = TestClient(app).post(
        "/v1/research",
        json={"query": "How is Nvidia being challenged in AI chips?"},
    )

    assert response.status_code == 503
    assert "No public sources" in response.json()["detail"]
