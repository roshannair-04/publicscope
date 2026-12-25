# PublicScope — Day 4 engineering log

**Date:** 24 December 2026 · **Project:** PublicScope Lab (local-first MVP)

## Objective

Improve a working agentic research system that originally felt like a five-minute investigation, without sacrificing evidence quality. Hardware: MacBook Air M1, 8 GB RAM. Model: Ollama Qwen2.5 3B. No paid AI APIs.

## Measured results (same Nvidia question)

Question: How is Nvidia's dominance in AI chips being challenged?

| Run | Client wall time | Sources | Articles read | Accepted claims | Report findings | Model calls | Rounds | Omitted sources | Rejected claims | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Original user estimate | ~300s | — | — | — | — | — | — | — | — | — |
| Instrumented baseline | 113.04s | 18 | 15 | 11 | — | 9 | 3 | — | — | Partial |
| Optimized Quick | 34.30s | 8 | 3 | 3 | — | 2 | 1 | — | — | Partial |
| Optimized Deep | 89.86s | 20 | 12 | 4 | — | 9 | 3 | — | — | Partial |
| Live-progress/diagnostics Deep | 94.87s | 19 | 15 | 5 | 4 | 9 | 3 | 10 | 1 | Partial |
| Required-source schema Deep | 105.96s | 20 | 12 | 10 | 9 | 8 | 3 | 0 | 0 | Partial |

The optimized Quick run was 2.6× faster than optimized Deep, but it intentionally searches less. Deep after optimization was roughly 20.5% faster than the instrumented baseline before fixing the quality regression. These are individual live measurements, not controlled repeated benchmarks. Web results varied, model warm-up varied, and runs were not guaranteed to have equal evidence. The final schema run incurred 8.43s of model loading versus ~0.03s on the preceding run's first call. Do not claim all speed improvements are caused by code changes.

## Profiling findings

Baseline backend wall time: 112.91s. Search: 10.17s; article retrieval: 14.93s; claim extraction: 62.03s; coverage evaluation: 25.77s; report: ~0.01s. Claim extraction plus coverage evaluation accounted for ~77.8% of time. Ollama inference, not Markdown composition, was the primary bottleneck. Article retrieval was already concurrent (three downloads), as was initial multi-query search. Avoid blindly parallelizing model calls on the memory-limited M1.

## The important bug: valid JSON, incomplete task

After shortening prompts, Deep claim counts fell. New diagnostics exposed 10 omitted sources among 15 examined articles, one rejected entry, zero malformed batches and no duplicates. The old `claims` list permitted fewer entries than supplied articles, so a valid response could silently skip articles.

**Fix:** use a dynamic JSON schema with one required property per source (`source_1`, `source_2`, etc.), each containing `span_id` and `statement`. Allowed passage IDs are constrained per article. A zero span with empty statement explicitly denotes irrelevance. Backend validation still rejects bad passages, unknown keys and invalid statements; valid decisions survive a malformed sibling entry. Exact article/excerpt duplicates are skipped without removing the source from the library. The model does not write the quotation; the backend copies the selected passage.

Final live benchmark: 12 examined, 10 accepted claims, 2 judged irrelevant, 0 omissions, 0 rejections, 0 extraction failures, 9 report findings. The schema fix eliminated omissions in this single observed benchmark, not necessarily for every question. Source-linked does not guarantee truth, entailment or publisher independence. Coverage remained partial. Semantic duplicate removal and independent fact checking remain open.

## Engineering changes

1. Request-scoped stage timings and Ollama token/generation/load metrics.
2. Quick (one round, up to 8 results and 4 article attempts) and Deep (up to 3 rounds, 20 results) modes.
3. Compact prompts; exact duplicate input filtering; explicit per-source schema.
4. NDJSON pipeline events through the Next.js same-origin proxy. UI renders actual events, not simulated progress. Browser cancellation may not interrupt every already-running blocking fetch.
5. SQLite local persistence: completed report snapshots, recent history retrieval, and bounded article text cache. Cache expires after six hours by default, is capped at 256 entries and 100,000 characters per entry; new questions rerank cached text. Search, LLM extraction and assessment still run fresh. Cache benefits on real live workloads have not yet been measured. Report history and article cache are separate; notes, pins and bookmarks remain session-only. Local single-user API is not ready for public hosting.

## Reproduce

Run Ollama, then FastAPI from the lab root. Sequentially run:

```bash
uv run python scripts/benchmark.py --mode quick --output quick-report.json
uv run python scripts/benchmark.py --mode deep --output deep-report.json
```

Record client time, stage durations, model calls/tokens, cache hits, articles, claims, findings, omitted/rejected/irrelevant sources and coverage. For controlled experiments use fixed article fixtures, identical model state and multiple runs; report median and range. To disable cached article reads/writes for comparisons, start the backend with `PUBLICSCOPE_ARTICLE_CACHE_TTL_SECONDS=0`. Cache hits only avoid article downloads; they do not skip Ollama calls.

## Interview explanation (truthful summary)

I built a local-first agentic research pipeline in FastAPI with an Ollama-hosted model and a Next.js evidence workspace. A five-minute subjective delay prompted stage-level instrumentation. The first measured run showed 77.8% of wall time in claim extraction and evaluation, leading to bounded research modes and prompt optimization. I noticed a claim-count regression and added omission diagnostics, discovering that a valid array response could omit many articles. I replaced the array with required per-source structured fields, validated passage IDs in code, and observed zero omissions in a live benchmark, with 10 accepted claims from 12 examined articles. I retained honest partial-coverage warnings and separated historical reports from short-lived article caching.

## Next tasks

- Verify history restoration after server restart and measure cold/warm cache behavior on the Mac.
- Evaluate passage entailment, contradiction handling, source independence and semantic duplicate findings.
- Add persistent notes if needed; improve demo documentation, error handling and deployment security.
