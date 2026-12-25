import asyncio
import html
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from urllib.parse import quote_plus, urljoin, urlparse

import httpx
from ddgs import DDGS
from ddgs.exceptions import DDGSException

from app.schemas import Source


class WebSearchService:
    backends = ("duckduckgo", "brave", "wikipedia", "mojeek")

    def __init__(self, results_per_query: int = 5) -> None:
        self.results_per_query = results_per_query

    async def search_many(self, queries: Iterable[str]) -> list[Source]:
        batches = await asyncio.gather(*(self.search(query) for query in queries))
        return self._deduplicate(source for batch in batches for source in batch)

    async def search(self, query: str) -> list[Source]:
        return await asyncio.to_thread(self._search_sync, query)

    def _search_sync(self, query: str) -> list[Source]:
        valid_results: list[Source] = []

        with DDGS(timeout=8) as search_client:
            for backend in self.backends:
                try:
                    results = search_client.text(
                        query,
                        backend=backend,
                        max_results=self.results_per_query,
                    )
                except DDGSException:
                    continue

                valid_results.extend(
                    Source(
                        title=item.get("title") or "Untitled source",
                        url=self._normalize_url(item["href"], backend),
                        snippet=item.get("body") or "",
                        search_query=query,
                    )
                    for item in results
                    if self._normalize_url(item.get("href"), backend)
                )
                valid_results = self._deduplicate(valid_results)
                if len(valid_results) >= self.results_per_query:
                    break

        if len(valid_results) < self.results_per_query:
            valid_results.extend(self._search_google_news(query))
            valid_results = self._deduplicate(valid_results)

        return valid_results[: self.results_per_query]

    def _search_google_news(self, query: str) -> list[Source]:
        """Use Google's public RSS feed as a no-key fallback search source."""
        encoded_query = quote_plus(query)
        url = (
            "https://news.google.com/rss/search"
            f"?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
        )

        try:
            response = httpx.get(
                url,
                timeout=10.0,
                follow_redirects=True,
                headers={"User-Agent": "PublicScope/0.1 research client"},
            )
            response.raise_for_status()
            root = ET.fromstring(response.content)
        except (httpx.HTTPError, ET.ParseError):
            return []

        sources: list[Source] = []
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "Untitled source").strip()
            link = (item.findtext("link") or "").strip()
            description = self._clean_html(item.findtext("description") or "")
            if not self._normalize_url(link, "google_news"):
                continue
            sources.append(
                Source(
                    title=title,
                    url=link,
                    snippet=description,
                    search_query=query,
                )
            )
            if len(sources) >= self.results_per_query:
                break
        return sources

    @staticmethod
    def _clean_html(value: str) -> str:
        without_tags = re.sub(r"<[^>]+>", " ", value)
        return re.sub(r"\s+", " ", html.unescape(without_tags)).strip()

    @staticmethod
    def _normalize_url(value: str | None, backend: str) -> str | None:
        if not value:
            return None
        if value.startswith("/") and backend == "brave":
            value = urljoin("https://search.brave.com", value)
        parsed = urlparse(value)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            return value
        return None

    @staticmethod
    def _deduplicate(sources: Iterable[Source]) -> list[Source]:
        unique: dict[str, Source] = {}
        for source in sources:
            unique.setdefault(str(source.url), source)
        return list(unique.values())
