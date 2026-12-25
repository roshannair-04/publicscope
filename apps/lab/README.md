# PublicScope Lab

This is the isolated local-first research engine for the PublicScope five-day MVP.
It retrieves public articles, extracts source-linked claims, assesses evidence
coverage, streams actual progress, and saves completed cited reports locally.

## Five-day MVP architecture

```mermaid
flowchart TD
 UI[Next.js workspace] --> Proxy[Same-origin API proxy]
 Proxy --> API[FastAPI]
 API --> Search[Query planning and public search]
 Search --> Read[Article extraction]
 Read <--> Cache[(SQLite article cache)]
 Read --> Model[Ollama Qwen2.5 3B]
 Model --> Claims[Per-source claim and span validation]
 Claims --> Coverage[Coverage assessment]
 Coverage -->|Material gap and remaining budget| Search
 Coverage --> Report[Cited report and evidence overview]
 Report --> History[(SQLite report history)]
 API -->|NDJSON progress and result| Proxy
```

See `docs/DAY4_ENGINEERING_LOG.md` and `docs/DAY5_RELEASE_NOTES.md` for
benchmark measurements, the schema bug, demo script, and final smoke tests.

## Run locally

```bash
uv sync
# Optional: copy .env.example to .env only if .env does not already exist
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`, then try `POST /v1/research` with:

```json
{
  "query": "How is Nvidia's AI chip dominance being challenged?"
}
```

The search layer is free and needs no API key. Ollama remains optional for the
retrieval slice. To prepare the local model for the planning stage:

```bash
brew install ollama
ollama serve
ollama pull qwen2.5:3b
```

Check `GET /health/llm` after Ollama starts. The endpoint reports availability
without taking down the API when the model service is offline.

## Run the agent

Use `POST /v1/agent/research` in Swagger with the same JSON query. This endpoint
requires Ollama and the configured model. Allow a few minutes for the initial
model load and research rounds on an M1.

The response includes each round's queries, source counts, extracted article
count, evidence assessment, gaps, follow-up query, and relevant source IDs
(one-based indices in the final sources list). The last status explains why
research stopped. Sources include the publisher URL, a selected text excerpt
and extraction status if extraction was attempted. If a page cannot be read,
the response retains the original search result and an error category.

Google News URLs are resolved on a best-effort basis before extraction using
Trafilatura. Public article downloads are restricted to HTTP(S), public network
addresses, bounded redirects and a 2 MB response cap. Paywalled or inaccessible
articles may provide no usable text. Six articles per round are attempted.
The model receives a bounded set of excerpts and headlines to fit the local
context. Sufficiency requires cited excerpts from two publisher domains;
this is an adequacy assessment, not a guarantee of accuracy or independence.

The agent uses an explicit three-round limit, allows one model reformulation
if a follow-up query is empty or repeated, deduplicates sources, and stops if
searches return no new results. Keep this lab local pending production security
review and citation validation.

## Generate a cited report

Use `POST /v1/agent/report` in Swagger with the same research query. This is the
new claim-based research path; the existing research endpoints remain intact.
It extracts at most one relevant claim from each readable article in small
batches. The model selects a numbered passage, and Python copies the exact
supporting text from that article after validating the source and passage IDs.
Claims remain available across search rounds, and coverage is assessed against
the accumulated claims.

The response contains `claims`, `sources_examined`, `rejected_claims`,
`claim_extraction_failures`, and a `report` object. The report includes
`coverage` (sufficient, partial or no_evidence), findings, citations, limitations,
unresolved questions, and ready-to-render Markdown. Citations are assembled from
the retrieved publisher URLs in code. If the research budget is exhausted,
the endpoint can still return available claims and a partial report.

Passage ID validation checks provenance only. Claim paraphrases, relevance,
publisher independence, reliability and factual accuracy still require review.
Expect more local inference calls than with the original research endpoint.

## Test

```bash
uv run pytest
```

## Current boundaries

- Maximum of three agent rounds and twenty unique sources
- Original retrieval endpoint remains available
- Maximum source count is configurable
- Quick mode: one round, up to 8 sources and 4 article retrieval attempts
- Deep mode: up to three rounds, 20 sources, and 6 article attempts per round
- Report and stream endpoints: POST /v1/agent/report and /v1/agent/report/stream with {query, mode}
- Local SQLite completed-report history: GET /v1/investigations and GET /v1/investigations/{id}
- SQLite article text cache: 6-hour TTL, maximum 256 entries, reranked per question
- Next.js frontend at http://localhost:3000/research (start in the original publicscope/apps/web folder with npm run dev); same-origin API forwards to FastAPI
- No authentication, paid AI API, or persistent background worker; local single-user use only
- Notes, bookmarks and pins remain session-only. Source-linked claims are not independently verified.

## Configuration and benchmarking

The backend uses `PUBLICSCOPE_OLLAMA_BASE_URL` (default `http://127.0.0.1:11434`),
`PUBLICSCOPE_OLLAMA_MODEL` (`qwen2.5:3b`), `PUBLICSCOPE_DATABASE_PATH`
(`.publicscope/publicscope.sqlite3`), and `PUBLICSCOPE_ARTICLE_CACHE_TTL_SECONDS`
(`21600`, set to `0` to disable caching). Next.js uses `PUBLICSCOPE_API_BASE_URL`
(`http://127.0.0.1:8000`). Keep the database private; it includes queries, reports,
and cached article text. The default database folder is ignored by Git.

```bash
uv run python scripts/benchmark.py --mode quick --output quick-report.json
uv run python scripts/benchmark.py --mode deep --output deep-report.json
```

Run sequentially. Model warm-up, prompt caching and changing search results
affect live timings. Do not commit private benchmark outputs. Do not expose
the local API publicly without authentication, rate limits and a security review.
