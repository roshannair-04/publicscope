# PublicScope MVP — polish follow-up (26 Dec 2026)

## Reported real-device performance

User-reported UI timings: Deep ~54 s, Quick ~36 s. Search topic, cache state and evidence counts were not provided, so these are observations, not a controlled benchmark or a guarantee.

## Changes

- Root / and /research now share the same page component. The previous homepage should be backed up before installing this targeted replacement. No original Hero file is deleted.
- AnimatePresence now owns the entire home/loading/result switch, fading each out before fading in the next. A slow, seven-second revolution of the existing PublicScope brand mark runs while researching. Reduced-motion preference disables the rotation and movement. Cancel restores the entered question. Actual backend events remain visible, with no artificial wait for model output.
- The coverage evaluator's existing summary field now requests a short research synthesis ending in selected claim IDs. The server accepts only bounded text with references to selected claims; it maps those IDs to source links in the Markdown and evidence inspectors in the UI. This does not verify semantic entailment. Invalid or absent references fall back to the existing cited evidence overview, including archived pre-upgrade reports.
- No extra LLM request, model, package, or database migration is added. The changed prompt and generated content may change latency, relevance and round count; rebenchmark on the Mac.
- 66 Python tests passed (including citation rejection, fallback, and a streamed summary with exactly two calls in a Quick fixture). Next.js production build and TypeScript passed against the frontend fixture; both prerendered routes contain the research mode selector. Browser animation and live-model behavior were not verified here (browser executable unavailable and production HTTP fixture startup failed on the sandbox network interface). The Mac smoke test is required.

## Mac smoke test

Before extraction, stop both dev servers and back up the existing frontend source and changed backend files. Keep Ollama running. Extract the ZIP into Documents; it includes targeted files under publicscope and publicscope-lab and does not overwrite the database or configuration. Start FastAPI on port 8000 and Next.js on 3000. Open both / and /research and verify the same UI. Run Quick then Deep, inspect the summary citations and export. Summary may be absent if Qwen does not return usable citation IDs; evidence overview remains available. Verify cancellation, history restore, and animation. Record times and model call counts.
