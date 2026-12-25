"""Bounded retrieval of publicly accessible article text."""
import asyncio
import ipaddress
import re
import socket
import sqlite3
from threading import Lock
from urllib.parse import urljoin, urlsplit

import httpx
from googlenewsdecoder import gnewsdecoder
from trafilatura import extract

from app.schemas import Source
from app.services.storage import ResearchStore


class ArticleService:
    MAX_BYTES = 2_000_000
    MAX_REDIRECTS = 4
    EXCERPT_LENGTH = 1600
    MAX_PER_ROUND = 6

    def __init__(self, max_per_round: int | None = None, *, store: ResearchStore | None = None, cache_ttl_seconds: int = 0) -> None:
        self.max_per_round = max_per_round if max_per_round is not None else self.MAX_PER_ROUND
        self.store = store
        self.cache_ttl_seconds = cache_ttl_seconds
        self.cache_hits = 0
        self._cache_lock = Lock()

    async def enrich(self, sources: list[Source], question: str) -> list[Source]:
        pending = [source for source in sources if source.content_status == "not_attempted"]
        selected, deferred, publishers = [], [], set()
        for source in pending:
            publisher = (
                source.title.rsplit(" - ", 1)[-1].casefold()
                if self._is_google_article(str(source.url))
                else urlsplit(str(source.url)).hostname
            )
            if publisher in publishers:
                deferred.append(source)
            else:
                selected.append(source)
                publishers.add(publisher)
        selected = (selected + deferred)[:self.max_per_round]
        semaphore = asyncio.Semaphore(3)

        async def fetch(source: Source) -> Source:
            async with semaphore:
                try:
                    return await asyncio.wait_for(
                        asyncio.to_thread(self._enrich_one, source, question),
                        timeout=45.0,
                    )
                except asyncio.TimeoutError:
                    return self._unavailable(source, "timeout")

        enriched = await asyncio.gather(*(fetch(source) for source in selected))
        updates = {str(source.url): source for source in enriched}
        return [updates.get(str(source.url), source) for source in sources]

    @staticmethod
    def _is_google_article(url: str) -> bool:
        parts = urlsplit(url)
        return parts.hostname == "news.google.com" and parts.path.startswith(
            ("/rss/articles/", "/articles/", "/read/")
        )

    @staticmethod
    def _public_address(url: str) -> tuple[str, str]:
        parts = urlsplit(url)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.port not in {None, 80 if parts.scheme == "http" else 443}
        ):
            raise ValueError("Not a supported public web URL")
        host = parts.hostname
        addresses = {
            entry[4][0]
            for entry in socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80),
                                            type=socket.SOCK_STREAM)
        }
        resolved = [ipaddress.ip_address(ip) for ip in addresses]
        if not resolved or any(
            not ip.is_global or ip.is_multicast or ip.is_reserved for ip in resolved
        ):
            raise ValueError("Non-public network address")
        # Pin the connection to a vetted IP to avoid a second DNS lookup.
        return host, sorted(addresses, key=lambda ip: ":" in ip)[0]

    def _download(self, url: str) -> tuple[str, bytes]:
        for _ in range(self.MAX_REDIRECTS + 1):
            host, address = self._public_address(url)
            target = httpx.URL(url).copy_with(host=address)
            # A new client per hop avoids reusing a connection for another host.
            with httpx.Client(timeout=8.0, follow_redirects=False, trust_env=False) as client:
                with client.stream(
                    "GET", target,
                    headers={"Host": host, "User-Agent": "PublicScope/0.1 research client",
                             "Accept": "text/html,application/xhtml+xml"},
                    extensions={"sni_hostname": host},
                ) as response:
                    if response.is_redirect and response.headers.get("location"):
                        url = urljoin(url, response.headers["location"])
                        continue
                    response.raise_for_status()
                    if "html" not in response.headers.get("content-type", "").lower():
                        raise ValueError("Unsupported content type")
                    chunks = bytearray()
                    for chunk in response.iter_bytes():
                        chunks.extend(chunk)
                        if len(chunks) > self.MAX_BYTES:
                            raise ValueError("Article exceeds download limit")
                    return url, bytes(chunks)
        raise ValueError("Too many redirects")

    def _enrich_one(self, source: Source, question: str) -> Source:
        url = str(source.url)
        try:
            cached = None
            if self.store:
                try:
                    cached = self.store.get_article(url, self.cache_ttl_seconds)
                except (sqlite3.Error, OSError):
                    pass  # Cache is optional; research must still work.
            if cached:
                resolved_url, article = cached
                with self._cache_lock:
                    self.cache_hits += 1
            else:
                if self._is_google_article(url):
                    decoded = gnewsdecoder(url, timeout=6.0)
                    if not decoded.get("success"):
                        return self._unavailable(source, "publisher_resolution_failed")
                    url = decoded["decoded_url"]
                resolved_url, body = self._download(url)
                if self._is_google_article(resolved_url):
                    raise ValueError("Publisher resolution failed")
                article = (extract(body, url=resolved_url, include_comments=False, include_tables=False,
                                   favor_precision=True) or "")[:100_000]
            excerpt = self._select_excerpt(article, question)
            if len(excerpt) < 250 or len(excerpt.split()) < 40:
                return self._unavailable(source, "insufficient_readable_text")
            result = Source.model_validate({
                **source.model_dump(), "article_url": resolved_url,
                "article_excerpt": excerpt, "content_status": "extracted",
            })
            if self.store and not cached:
                try:
                    self.store.put_article(str(source.url), resolved_url, article, self.cache_ttl_seconds)
                except (sqlite3.Error, OSError):
                    pass
            return result
        except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError):
            return self._unavailable(source, "unreachable_or_restricted")

    @staticmethod
    def _unavailable(source: Source, reason: str) -> Source:
        return source.model_copy(update={"content_status": "unavailable", "content_error": reason})

    @classmethod
    def _select_excerpt(cls, article: str, question: str) -> str:
        terms = {word for word in re.findall(r"\w+", question.casefold()) if len(word) > 3}
        paragraphs = [line.strip() for line in article.splitlines() if len(line.strip()) >= 80]
        ranked = sorted(
            paragraphs,
            key=lambda text: len(terms.intersection(re.findall(r"\w+", text.casefold()))),
            reverse=True,
        )
        return "\n\n".join(ranked)[:cls.EXCERPT_LENGTH]
