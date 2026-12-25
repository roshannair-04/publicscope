# PublicScope — Day 5 MVP release notes

**Date:** 25 December 2026. Local M1 / 8 GB / Qwen2.5 3B. This is the five-day MVP, not the entire PublicScope vision.

## Measured cache validation

Same Quick question, fresh temporary SQLite database on port 8001, then repeated immediately. The normal history database was not used.

| Metric | Cold article cache | Warm article cache |
|---|---:|---:|
| Client time | 39.69s | 20.19s |
| Backend time | 39.55s | 20.04s |
| Search | 4.57s | 3.69s |
| Article retrieval | 4.74s | 1.30s |
| Claim extraction | 22.54s | 8.21s |
| Coverage evaluation | 7.70s | 6.83s |
| Sources / read articles | 8 / 3 | 8 / 3 |
| Cache hits | 0 | 3 |
| Claims / findings | 3 / 3 | 3 / 3 |
| Model calls | 2 | 2 |
| Omissions / rejections / failures | 0 / 0 / 0 | 0 / 0 / 0 |
| Coverage | Partial | Partial |

Retrieval was 72.6% shorter (3.44 seconds saved); measured client time was 49.1% shorter. The second run also benefited from Ollama's warm model and prompt processing: first-call load fell from 7.98s to 0.033s, first-call prompt evaluation from 6.58s to 0.097s. **Do not attribute the entire end-to-end improvement to SQLite.** Only one live cold/warm pair was measured; equal counts do not prove identical claim text or accuracy. Repeated controlled tests with fixed fixtures are needed to generalize.

## Final assembly

- Evidence overview with up to three existing cited findings, favoring publisher diversity. No extra model inference or unsupported summary text. Full findings and gaps remain visible; older reports use the first three available findings in the UI.
- Overview, Findings, Sources, Activity and Notes tabs. Evidence inspector remains available from each selected claim. Cached sources, duration, coverage and saved state are exposed when recorded.
- Main homepage integration is a conflict-checked Git patch. It changes only the page entry component; the previous Hero and investigation code remain in the repo. `/research` remains functional if the patch cannot be applied.
- Backend automated suite: 60 passed in the development environment. Next.js 16.3 production build and TypeScript passed against the published-branch frontend fixture. An end-to-end HTTP fixture test exercised the patched homepage, Next.js streaming proxy, actual FastAPI with mocked search/model replies, cited overview, SQLite save, and exact report restoration. Final live UI and homepage still require the user's Mac smoke test; no fresh live model or full local frontend repository was tested here.

## Final smoke test (Mac)

1. Stop temporary port 8001 backend. Start normal port 8000 backend, Ollama and frontend.
2. Run `uv run pytest -q` in lab; run `npm run build` in frontend with the development server stopped.
3. Open `/research`, Quick mode, submit the known question. Observe actual stage events and report coverage; verify overview links open the claimed evidence.
4. Inspect a source passage, filter cited sources, bookmark a finding, pin a source, add a note and export the Markdown. Notes and pins are session-only.
5. Reload page, open Saved investigations, verify report restores without rerun. Restart FastAPI and repeat.
6. Apply the optional homepage patch only if `git apply --check` passes, then load `/` and run a fresh query. Check invalid query handling and missing-backend error.
7. Run Deep once on a different public topic and inspect accepted claims manually; verify insufficient coverage remains visible.

## Demo script (2–3 minutes)

**0:00 – 0:30:** PublicScope is a local-first research agent that gathers public evidence and presents source-linked findings. Show Quick and Deep modes and the homepage.

**0:30 – 1:15:** Submit a Quick question and show real pipeline stages. If using a saved report for time, identify it as a historical snapshot.

**1:15 – 2:00:** Show overview, source citations, exact passage inspection, unresolved questions and research activity. Source provenance does not independently prove truth.

**2:00 – 2:30:** Show history restoration and Markdown export. Explain the dynamic per-source schema bug, zero omissions in one confirmed Deep run, and the measured ~20-second warm Quick run with three cache hits. Explain confounds rather than claiming guaranteed performance.

**Closing:** FastAPI, Next.js, SQLite and local Ollama. No paid AI API used. Next steps: semantic validation, better synthesis, broader research sources, graph and timeline, security before public hosting.
