# PublicScope

**Understand the story behind the story.**

PublicScope is a local-first, evidence-oriented research application. Ask a question, review source-linked findings, inspect the exact selected passage, and see what remains unresolved.

## Try the demo

The static demo contains two hand-authored fictional investigations and their six bundled fictional source documents. It demonstrates evidence inspection, summaries, reports, and session notes without a live AI model. It does not claim to run a real investigation. See [demo deployment](docs/DEMO_DEPLOY.md) for hosting and [local setup](docs/LOCAL_MVP.md) for running the full research engine.

## Features (local MVP)

- Quick and Deep research budgets, follow-up searches, progress streaming
- Source-linked claims, evidence inspector, unresolved questions, report export
- Local investigation history and article cache in SQLite
- Ollama Qwen2.5 3B via FastAPI; Next.js and TypeScript frontend
- No paid model API required for local development

Source-linked claims are not independently fact-checked. Coverage is an assessment of selected evidence, not a guarantee of accuracy. Notes, pins and bookmarks remain session-only.

## Repository

| Path | Role |
| --- | --- |
| `apps/web` | Next.js landing, research UI, API proxy and demo |
| `apps/lab` | FastAPI research engine, tests, benchmark script |
| `docs` | Setup, deployment and design notes |

## Run the full project locally

See [local setup](docs/LOCAL_MVP.md). Start Ollama with the Qwen2.5 3B model, the FastAPI server on port 8000 and Next.js on port 3000. Local databases and environment secrets should never be committed.

## Validation and performance

The imported backend passed 66 tests on an M1 MacBook Air. Reported recent runs took approximately 36 seconds in Quick mode and 54 seconds in Deep mode; earlier warm Quick benchmarking reached 20.19 seconds. These are single-run observations under different conditions, not guaranteed speeds or a quality-controlled comparison. See [engineering notes](apps/lab/docs/DAY5_RELEASE_NOTES.md) for method and limitations.

## Status

v0.1.0 is a local research MVP. Only the explicitly fictional demo is intended for static public hosting. Full cloud inference and production security remain future work.
