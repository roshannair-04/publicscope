# PublicScope v0.1 — Local MVP

PublicScope combines a Next.js research interface with a local FastAPI agent and Ollama. It is not deployed yet.

## Try the demo without the backend

From the repository root:

```bash
cd apps/web
npm ci
npm run dev
```

Open http://localhost:3000/demo or select **Try demo** on the homepage.

This route uses two original hand-authored fictional investigations and six bundled fictional source documents, not recorded live searches. The examples demonstrate the existing overview, claim-linked evidence inspector, source library, illustrative activity, notes, pins and Markdown export. Filtering searches only the example catalog. No network research, FastAPI, model or database is needed. Next.js still runs locally. The exported Markdown explicitly labels the example fictional. Live mode does not silently fall back to a demo.

Fixtures: `apps/web/src/lib/demo-investigations.ts`; sample source files: `apps/web/public/demo/sources/`; page: `apps/web/src/app/demo/page.tsx`.

## Live mode

The working backend was developed separately in `~/Documents/publicscope-lab`. For a single-repo snapshot, copy its intended source files into the new `apps/lab` folder. Do not include local databases, cached article text, environment secrets, virtual environments or downloaded models. Do not delete or modify the working separate folder. No migration is needed to continue using the original local database.

Terminal 1, from `apps/lab` (or the original standalone lab):
```bash
uv sync
uv run pytest -q
uv run uvicorn app.main:app --reload --port 8000
```

Terminal 2:
```bash
ollama serve
```
If the model is not installed, run `ollama pull qwen2.5:3b` in another terminal once.

Terminal 3, from `apps/web`:
```bash
npm ci
npm run dev
```

Open http://localhost:3000 for live investigations. The default proxy targets http://127.0.0.1:8000. The database is local to the backend working directory (a fresh copy of the backend therefore starts with a new database). The agent reads public articles and generates source-linked candidate claims. Coverage and citations do not independently establish factual accuracy. Notes, pins and bookmarks are session-only.

## Verification and release scope

The demo uses the existing live-report parser, source inspector and presentation. The Next.js fixture build and TypeScript checks passed, including prerendering /demo. The source passages were checked against their actual bundled documents. Interactive browser verification and Git commit/push must be done on the user's Mac. No new backend routes, model calls, dependencies or database changes are required.

See apps/lab/docs for the Day 4 and Day 5 engineering reports and benchmark notes. Results are limited to the reported test runs and local hardware. Before public deployment, review security, quotas, privacy, source rights, model reliability and the limits of hosting local inference.
