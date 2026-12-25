import socket
from unittest.mock import patch

import pytest

from app.schemas import Source
from app.services.articles import ArticleService


def make_source(url="https://example.com/report"):
    return Source(
        title="AI chip market report", url=url, snippet="A headline", search_query="AI chips"
    )


def test_extracts_article_text(monkeypatch):
    service = ArticleService()
    text = (
        "AI chip manufacturers are investing in new accelerator architectures. "
        "The report describes multiple product launches and evaluates their implications "
        "for customers, developers and data center operators. The authors discuss the "
        "tradeoffs between memory bandwidth, software compatibility, power consumption "
        "and hardware deployment costs. "
    ) * 5
    html = f"<html><body><article><h1>AI chip market report</h1><p>{text}</p></article></body></html>"
    monkeypatch.setattr(service, "_download", lambda url: (url, html.encode()))
    result = service._enrich_one(make_source(), "AI chip manufacturers")
    assert result.content_status == "extracted"
    assert "accelerator architectures" in result.article_excerpt
    assert len(result.article_excerpt) <= service.EXCERPT_LENGTH


def test_google_news_resolves_to_publisher(monkeypatch):
    service = ArticleService()
    monkeypatch.setattr("app.services.articles.gnewsdecoder", lambda url, timeout: {
        "success": True, "decoded_url": "https://publisher.example.com/report",
    })
    with patch.object(service, "_download", return_value=(
        "https://publisher.example.com/report", b"<html>Headline only</html>"
    )) as download:
        result = service._enrich_one(make_source("https://news.google.com/rss/articles/abc"), "AI")
    download.assert_called_once_with("https://publisher.example.com/report")
    assert result.content_status == "unavailable"


def test_google_news_failure_is_graceful(monkeypatch):
    monkeypatch.setattr("app.services.articles.gnewsdecoder", lambda url, timeout: {
        "success": False,
    })
    result = ArticleService()._enrich_one(make_source("https://news.google.com/rss/articles/abc"), "AI")
    assert result.content_status == "unavailable"
    assert result.article_excerpt == ""


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://169.254.169.254/", "http://[::1]/",
    "http://192.168.1.1/", "http://224.0.0.1/",
    "https://example.com:8443/", "https://user@example.com/",
])
def test_private_or_unsupported_networks_rejected(url):
    with pytest.raises(ValueError):
        ArticleService._public_address(url)


def test_dns_resolution_is_checked(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 443))
    ])
    with pytest.raises(ValueError, match="Non-public"):
        ArticleService._public_address("https://example.com/report")


@pytest.mark.asyncio
async def test_quick_article_budget(monkeypatch):
    service = ArticleService(max_per_round=4)
    monkeypatch.setattr(service, "_enrich_one", lambda source, question: service._unavailable(source, "test"))
    results = await service.enrich([make_source(f"https://example.com/report/{i}") for i in range(8)], "AI chips")
    assert sum(s.content_status == "unavailable" for s in results) == 4
    assert sum(s.content_status == "not_attempted" for s in results) == 4
