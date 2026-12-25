# Deploy the demo only

The hosted site is a **static export of the fictional demo**. Live research remains local. The static build copies only the hosted landing and demo pages, shared report UI, brand, schema/parser, CSS, fixture data and six bundled sources into a temporary app. It deliberately omits API routes, live research, the backend, local databases and private environment files. The temporary app sets Next.js output to export and is removed after the build.

## Local verification

From the repository root:

```bash
cd apps/web
npm ci
node scripts/build-demo.mjs
python3 -m http.server 4173 --directory demo-out
```

Visit http://localhost:4173/ for the branded public landing and http://localhost:4173/demo/ for the example list. Open both sample cards directly from the landing. Test both reports, source files, summary citations, the export, and the report's home link. /api/research/stream and /research should not be available here. Stop the static server with Ctrl+C. Normal `npm run dev` still serves the full local Next.js application; the full app's API proxy is not included in the demo export. Do not commit demo-out or the temporary build directory.

## Vercel Git deployment

Merge the reviewed release branch into main first. Import the repository into Vercel as a new project (not an existing unrelated project).

- Repository: roshannair-04/publicscope
- Production branch: main
- Root Directory: apps/web
- Framework Preset: Other
- Install Command: npm ci
- Build Command: node scripts/build-demo.mjs
- Output Directory: demo-out
- Environment variables: none needed

The included apps/web/vercel.json specifies the build configuration. Review the project settings and plan before deployment. Use a personal eligible tier if available; no paid inference API or server is required. Add the verified deployed URL to the repository About section and README after the live smoke test. The existing v0.1.0 tag refers to the local MVP commit, so do not move that tag to the new demo deployment commit.

Official references: https://nextjs.org/docs/app/guides/static-exports and https://vercel.com/docs/project-configuration/vercel-json.
