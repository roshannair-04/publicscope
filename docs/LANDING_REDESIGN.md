# PublicScope — landing redesign

## Design
The existing black/green brand becomes a restrained editorial research interface: a large tagline, a brand-derived geometric evidence lens with a slow CSS sweep, a search composer, and on-demand saved investigations. The three sample questions are suggestions, not live headlines or precomputed reports. The lens is illustrative, not a live knowledge graph. It is hidden on narrow screens and the sweep respects reduced-motion preferences.

## Navigation and functionality
Both / and /research use the same shared landing experience. The report brand links to / and resets the open workspace without deleting history. New investigation still resets the workspace at the current URL. As before, unsaved in-memory notes, bookmarks and pins are not durable across leaving the workspace. The text area supports Enter to submit, Shift+Enter for a line break, Escape to clear when focused, and / or Command/Ctrl+K to focus. Submission is disabled until the trimmed question is at least five characters. The mode controls retain the original quick and deep behavior. Saved reports load only when requested through either history button using the existing route.

## Scope and verification
Only frontend files change. No dependency, backend, database, API, model or research-mode budgets change. Next.js 16.3 production build and TypeScript passed against the existing frontend fixture; prerendered / and /research contain the new landing form, research mode, suggestions and history entry. Browser/interactive checks and subjective visual review remain to be done on the Mac because Chromium is not installed in the build workspace. Design Forge is local to the user's Mac and was not used here.

Smoke test:
- Check / and /research in a desktop and narrow browser.
- Try Quick and Deep, enter a question or prefill a suggested one.
- Verify loading, cancellation (query remains), summary and citations, and export.
- Click the report logo and confirm the home screen appears at /.
- Open saved investigations from either button, restore a report, and click New investigation.
- Test keyboard navigation and reduced motion.
