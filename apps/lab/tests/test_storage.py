from unittest.mock import AsyncMock

import time
import json
from fastapi.testclient import TestClient

from app.main import app
from app.llm.ollama import OllamaClient
from app.services.search import WebSearchService
from app.services.storage import ResearchStore
from app.services.articles import ArticleService
from test_report import article, claim_batch, candidate, coverage


def test_completed_report_is_restorable(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(return_value=[article(1), article(2)]))
    monkeypatch.setattr(OllamaClient, "complete", AsyncMock(side_effect=[claim_batch(candidate(1), candidate(2)), coverage([1, 2])]))
    client = TestClient(app)
    result = client.post("/v1/agent/report", json={"query": "Research AI chips"}).json()
    id = result["investigation_id"]
    assert id and result["created_at"]
    assert client.get("/v1/investigations").json()[0]["id"] == id
    assert TestClient(app).get(f"/v1/investigations/{id}").json() == result
    assert client.get("/v1/investigations/00000000-0000-0000-0000-000000000000").status_code == 404


def test_stream_saves_final_report_once(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(return_value=[article(1), article(2)]))
    monkeypatch.setattr(OllamaClient, "complete", AsyncMock(side_effect=[claim_batch(candidate(1), candidate(2)), coverage([1, 2])]))
    client = TestClient(app)
    events = [json.loads(line) for line in client.post("/v1/agent/report/stream", json={"query": "Research AI chips", "mode": "quick"}).text.splitlines()]
    result = events[-1]["report"]
    assert events[-1]["type"] == "result"
    assert len(client.get("/v1/investigations").json()) == 1
    assert client.get(f"/v1/investigations/{result['investigation_id']}").json() == result


def test_article_cache_expiry_and_disabled(tmp_path):
    store = ResearchStore(tmp_path / "memory.sqlite3")
    store.put_article("https://example.com/a", "https://example.com/a", "text", 60)
    assert store.get_article("https://example.com/a", 60) == ("https://example.com/a", "text")
    assert store.get_article("https://example.com/a", 0) is None
    with store.connection() as db:
        db.execute("UPDATE article_cache SET fetched_at = ?", (time.time()-120,))
    assert store.get_article("https://example.com/a", 60) is None


def test_article_cache_reranks_text_for_new_question(tmp_path, monkeypatch):
    store = ResearchStore(tmp_path / "memory.sqlite3")
    source = article(1).model_copy(update={"content_status": "not_attempted", "article_url": None, "article_excerpt": ""})
    text = ("Accelerator market companies invest in new hardware architectures and improve compatibility with software for customers in data centers. " * 4)
    store.put_article(str(source.url), "https://example.org/report", text, 60)
    service = ArticleService(store=store, cache_ttl_seconds=60)
    def forbidden(*args):
        raise AssertionError("Cache must avoid network download")
    monkeypatch.setattr(service, "_download", forbidden)
    result = service._enrich_one(source, "hardware architectures")
    assert result.content_status == "extracted"
    assert service.cache_hits == 1
    assert "hardware architectures" in result.article_excerpt
