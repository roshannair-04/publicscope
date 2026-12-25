"use client";

import Link from "next/link";
import { useState, type ReactNode, type Dispatch, type SetStateAction } from "react";
import { BrandMark } from "@/components/shared/BrandMark";
import { publisherName, safeHttpUrl, type LiveResearchResult, type ResearchClaim,
  type ResearchSource } from "@/lib/live-research";

const coverageLabels = {
  sufficient: "Sufficient coverage",
  partial: "Partial evidence",
  no_evidence: "No usable evidence",
};
const stopLabels = {
  sufficient: "Evidence judged sufficient",
  round_limit: "Research round limit reached",
  no_new_sources: "No new sources found",
  no_novel_query: "No new search query",
};
const sourceLabels = { extracted: "Article read", unavailable: "Article unavailable", not_attempted: "Search result" };
const tabs = ["Overview", "Findings", "Sources", "Activity", "Notes"] as const;
type Tab = typeof tabs[number];

function SourceLink({ source, children, demo = false }: { source: ResearchSource; children: ReactNode; demo?: boolean }) {
  const candidate = source.article_url ?? source.url;
  // Only the explicitly opted-in fictional demo can link to bundled source documents.
  const url = demo && /^\/demo\/sources\/[a-z0-9-]+\.txt$/.test(candidate)
    ? candidate : safeHttpUrl(candidate);
  return url ? (
    <a href={url} target="_blank" rel="noopener noreferrer" className="text-zinc-200 transition hover:text-[var(--accent)]">
      {children} <span aria-hidden="true" className="text-zinc-600">↗</span>
    </a>
  ) : <span>{children}</span>;
}

function downloadReport(result: LiveResearchResult, demo: boolean) {
  const blob = new Blob([result.report.markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = demo ? "publicscope-fictional-demo.md" : "publicscope-research.md";
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function LiveResearchWorkspace({ result, onNewInvestigation, demo = false }: {
  result: LiveResearchResult;
  onNewInvestigation: () => void;
  demo?: boolean;
}) {
  const [tab, setTab] = useState<Tab>("Overview");
  const [selectedId, setSelectedId] = useState<number | null>(result.report.findings[0]?.claim_id ?? null);
  const [bookmarks, setBookmarks] = useState<number[]>([]);
  const [pins, setPins] = useState<number[]>([]);
  const [showAllClaims, setShowAllClaims] = useState(false);
  const [sourceFilter, setSourceFilter] = useState<"all" | "cited" | "pinned">("all");
  const [notes, setNotes] = useState<{ id: string; content: string }[]>([]);
  const [draft, setDraft] = useState("");
  const sourceName = (source: ResearchSource) => demo ? "Bundled example" : publisherName(source);
  const selected = result.claims.find(claim => claim.claim_id === selectedId);
  const selectedSource = selected ? result.sources[selected.source_id - 1] : undefined;
  const citedIds = new Set(result.report.citations.map(citation => citation.source_id));
  const extracted = result.sources.filter(source => source.content_status === "extracted").length;
  const claims = showAllClaims ? result.claims : result.report.findings;
  const overview = result.report.overview_claim_ids?.length
    ? result.report.overview_claim_ids.map(id => result.report.findings.find(claim => claim.claim_id === id)).filter((claim): claim is ResearchClaim => !!claim)
    : result.report.findings.slice(0, 3);
  const toggle = (id: number, setter: Dispatch<SetStateAction<number[]>>) =>
    setter(current => current.includes(id) ? current.filter(value => value !== id) : [...current, id]);
  const addNote = () => {
    if (!draft.trim()) return;
    setNotes(current => [{ id: crypto.randomUUID(), content: draft.trim() }, ...current]);
    setDraft("");
  };

  const renderClaim = (claim: ResearchClaim) => {
    const source = result.sources[claim.source_id - 1];
    const active = selectedId === claim.claim_id;
    return (
      <article key={claim.claim_id} className={`border-b border-zinc-900 py-6 transition-colors ${active ? "bg-white/[0.025] px-4 -mx-4" : ""}`}>
        <button type="button" onClick={() => setSelectedId(active ? null : claim.claim_id)}
          aria-expanded={active} className="block w-full text-left">
          <div className="mb-3 flex items-center gap-3 text-xs text-zinc-500">
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)]" />
            Source-linked <span className="text-zinc-700">·</span> <span>[{claim.source_id}] {sourceName(source)}</span>
          </div>
          <h3 className="text-lg font-medium leading-7 tracking-tight text-zinc-100">{claim.statement}</h3>
        </button>
        <div className="mt-4 flex items-center gap-5 text-xs">
          <button type="button" onClick={() => setSelectedId(active ? null : claim.claim_id)}
            className="text-zinc-400 hover:text-white">{active ? "Hide evidence" : "Inspect evidence"}</button>
          <button type="button" aria-pressed={bookmarks.includes(claim.claim_id)}
            onClick={() => toggle(claim.claim_id, setBookmarks)}
            className={bookmarks.includes(claim.claim_id) ? "text-[var(--accent)]" : "text-zinc-600 hover:text-white"}>
            {bookmarks.includes(claim.claim_id) ? "Bookmarked" : "Bookmark"}
          </button>
        </div>
        {active && <div className="mt-5 border-l border-zinc-800 pl-4 lg:hidden">
          <p className="mb-2 text-xs text-zinc-500">Exact source passage</p>
          <blockquote className="text-sm leading-6 text-zinc-300">{claim.evidence_quote}</blockquote>
          <div className="mt-3 text-xs"><SourceLink source={source} demo={demo}>{source.title}</SourceLink></div>
        </div>}
      </article>
    );
  };

  return (
    <div
      className="relative min-h-screen bg-[#09090b] text-zinc-200">
      <header className="border-b border-zinc-800/70">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-5 md:px-10">
          <Link href="/" aria-label="PublicScope home" onClick={event => {
            if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) onNewInvestigation();
          }} className="flex shrink-0 items-center gap-2 rounded-md outline-offset-4 hover:opacity-80 focus-visible:outline-2 focus-visible:outline-[var(--accent)] sm:gap-3">
            <BrandMark className="h-8 w-8" active />
            <span className="display text-lg text-white">PublicScope</span>
          </Link>
          <div className="flex items-center gap-3 sm:gap-6">
            <button onClick={() => downloadReport(result, demo)} type="button" className="rounded-md border border-zinc-800 px-3 py-2 text-xs text-zinc-300 hover:border-zinc-500">Export report</button>
            <button onClick={onNewInvestigation} type="button" className="text-xs text-zinc-400 hover:text-white">{demo ? "Other examples" : "New investigation"} <span aria-hidden="true">{demo ? "↗" : "＋"}</span></button>
          </div>
        </div>
      </header>
      <div className="mx-auto max-w-7xl px-5 py-10 md:px-10 md:py-14">
        <div className="border-b border-zinc-800/70 pb-9">
          {demo && <div role="note" className="mb-5 rounded-lg border border-amber-800/70 bg-amber-950/25 px-4 py-3 text-sm text-amber-200">
            Fictional demo · Hand-authored sample records. No live search or AI inference ran. This is not a factual report.
          </div>}
          <div className="mb-4 flex flex-wrap items-center gap-3 text-xs">
            <span className="uppercase tracking-[0.16em] text-zinc-500">{demo ? "Example investigation" : (result.mode === "quick" ? "Quick investigation" : "Deep investigation")}</span>
            <span className={`rounded-full border px-3 py-1 ${result.report.coverage === "sufficient" ?
              "border-green-900 text-[var(--accent)]" : "border-amber-900 text-amber-300"}`}>
              {coverageLabels[result.report.coverage]}
            </span>
            <span className="text-zinc-500">{demo ? "Simulated coverage" : stopLabels[result.status]}</span>
            {result.performance && <span className="text-zinc-500">{(result.performance.total_ms / 1000).toFixed(1)}s</span>}
            <span className="text-zinc-500">{demo ? "Bundled snapshot" : result.investigation_id ? "Saved locally" : "Not saved"}</span>
            {!!result.article_cache_hits && <span className="text-zinc-500">{result.article_cache_hits} cached articles</span>}
          </div>
          <h1 className="max-w-4xl text-3xl font-medium leading-tight tracking-tight text-white md:text-5xl">{result.query}</h1>
          <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              [demo ? "Sample sources" : "Sources found", result.sources.length], [demo ? "Example documents" : "Articles read", extracted],
              ["Source-linked claims", result.claims.length], [demo ? "Illustrated rounds" : "Research rounds", result.rounds.length],
            ].map(([label, value]) => (
              <div key={label} className="border-t border-zinc-800 pt-3">
                <p className="text-xs text-zinc-500">{label}</p>
                <p className="mt-2 text-3xl font-medium tabular-nums text-white">{value}</p>
              </div>
            ))}
          </div>
        </div>

        <nav aria-label="Investigation sections" className="flex gap-7 overflow-auto border-b border-zinc-800/70 pt-2">
          {tabs.map(item => (
            <button type="button" key={item} aria-current={tab === item ? "page" : undefined}
              onClick={() => setTab(item)}
              className={`whitespace-nowrap border-b-2 py-4 text-sm transition ${tab === item ?
                "border-[var(--accent)] text-white" : "border-transparent text-zinc-500 hover:text-zinc-200"}`}>
              {item} {item === "Notes" && notes.length > 0 ? `(${notes.length})` : ""}
            </button>
          ))}
        </nav>

        {tab === "Overview" && <section className="grid gap-8 pt-8 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="min-w-0">
            {result.report.synthesis && <section className="mb-8 border-b border-zinc-800 pb-7">
              <h2 className="text-xl font-medium text-white">Research summary</h2>
              <p className="mt-4 text-lg leading-relaxed text-zinc-200">{result.report.synthesis.text}</p>
              <div className="mt-4 flex flex-wrap gap-2" aria-label="Summary citations">
                {result.report.synthesis.claim_ids.map(id => {
                  const claim = result.report.findings.find(item => item.claim_id === id);
                  return claim && <button key={id} type="button" onClick={() => { setSelectedId(id); setTab("Findings"); }}
                    className="rounded border border-zinc-700 px-2.5 py-1.5 text-xs text-[var(--accent)] hover:border-[var(--accent)]">
                    [{claim.source_id}] {sourceName(result.sources[claim.source_id - 1])}
                  </button>;
                })}
              </div>
              <p className="mt-3 text-xs leading-5 text-zinc-500">{demo ? "Hand-authored synthesis of fictional sample documents." : "Model-generated synthesis of selected claims; factual support has not been independently verified."}</p>
            </section>}
            <h2 className="text-xl font-medium text-white">Evidence overview</h2>
            <p className="mt-2 text-sm leading-6 text-zinc-500">{demo ? "Illustrative findings linked to the bundled fictional documents." : "Selected findings from retrieved articles, with no additional generated claims."}</p>
            {overview.length ? <div className="mt-5 space-y-3">{overview.map(claim => <article key={claim.claim_id} className="rounded-lg border border-zinc-800 bg-[#111113] p-5">
              <p className="text-base leading-7 text-zinc-200">{claim.statement}</p>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs"><span className="text-zinc-400">[{claim.source_id}] <SourceLink source={result.sources[claim.source_id - 1]} demo={demo}>{sourceName(result.sources[claim.source_id - 1])}</SourceLink></span>
                <button type="button" className="text-[var(--accent)] hover:underline" onClick={() => { setSelectedId(claim.claim_id); setTab("Findings"); }}>Inspect evidence →</button></div>
            </article>)}</div> : <p className="mt-5 rounded-lg border border-zinc-800 p-5 text-sm text-zinc-400">No source-linked findings are available for this investigation.</p>}
            <button type="button" onClick={() => setTab("Findings")} className="mt-5 rounded-md border border-zinc-700 px-4 py-2 text-sm hover:border-zinc-400">View all {result.report.findings.length} findings →</button>
          </div>
          <aside className="space-y-5">
            <section className="rounded-lg border border-zinc-800 p-5">
              <h2 className="text-sm font-medium text-white">Coverage</h2>
              <p className="mt-3 text-sm leading-6 text-zinc-300">{result.report.coverage === "sufficient" ? "The agent judged the collected evidence sufficient for a qualified answer." : result.report.coverage === "partial" ? "The available findings are incomplete. More evidence may be needed." : "The agent did not find usable source-linked claims."}</p>
              {result.report.unresolved_questions.length > 0 && <><h3 className="mt-5 text-sm font-medium text-white">Unresolved questions</h3><ul className="mt-3 list-disc space-y-2 pl-4 text-sm leading-6 text-zinc-400">{result.report.unresolved_questions.map((gap, i) => <li key={i}>{gap}</li>)}</ul></>}
            </section>
            <p className="text-xs leading-5 text-zinc-500">A source-linked claim is not independently verified. Inspect the cited passage before relying on a finding.</p>
          </aside>
        </section>}

        {tab === "Findings" && (
          <div className="grid gap-10 pt-8 lg:grid-cols-[minmax(0,1fr)_340px]">
            <section className="min-w-0">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-xl font-medium text-white">What the evidence suggests</h2>
                {result.claims.length > result.report.findings.length && (
                  <button type="button" onClick={() => setShowAllClaims(!showAllClaims)}
                    className="text-xs text-zinc-400 hover:text-white">{showAllClaims ? "Show report findings" : "Show all extracted claims"}</button>
                )}
              </div>
              <p className="mt-3 text-sm leading-6 text-zinc-500">{demo ? "Hand-authored claims linked to the exact sample passages." : "Model-generated claims linked to article passages. Independent factual verification is pending."}</p>
              {claims.length ? <div className="mt-2">{claims.map(renderClaim)}</div> :
                <p className="mt-8 rounded-md border border-zinc-800 p-5 text-sm text-zinc-400">No usable source-linked claims were found. Review the collected sources or ask a more specific question.</p>}
              {result.report.unresolved_questions.length > 0 && (
                <section className="mt-10 border-t border-zinc-800 pt-6">
                  <h2 className="text-lg font-medium text-white">Unresolved questions</h2>
                  <ul className="mt-4 list-disc space-y-3 pl-5 text-sm leading-6 text-zinc-400">{result.report.unresolved_questions.map((gap, index) => <li key={index}>{gap}</li>)}</ul>
                </section>
              )}
              <section className="mt-10 border-t border-zinc-800 pt-6">
                <h2 className="text-lg font-medium text-white">Limitations</h2>
                <ul className="mt-4 list-disc space-y-3 pl-5 text-sm leading-6 text-zinc-500">{result.report.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
              </section>
            </section>
            <aside className="hidden lg:block">
              <div className="sticky top-8 rounded-lg border border-zinc-800 bg-[#111113] p-5">
                <h2 className="text-sm font-medium text-white">Evidence inspector</h2>
                {selected && selectedSource ? (
                  <>
                    <div className="mt-5 text-xs text-zinc-500">Source [{selected.source_id}] · {sourceName(selectedSource)}</div>
                    <div className="mt-2 text-sm leading-6"><SourceLink source={selectedSource} demo={demo}>{selectedSource.title}</SourceLink></div>
                    <p className="mb-2 mt-6 text-xs text-zinc-500">Exact source passage</p>
                    <blockquote className="border-l border-[var(--accent)]/50 pl-4 text-sm leading-7 text-zinc-300">{selected.evidence_quote}</blockquote>
                    <button type="button" onClick={() => toggle(selected.source_id, setPins)} aria-pressed={pins.includes(selected.source_id)}
                      className="mt-5 rounded-md border border-zinc-800 px-3 py-2 text-xs text-zinc-300 hover:border-zinc-500">{pins.includes(selected.source_id) ? "Unpin source" : "Pin source"}</button>
                  </>
                ) : <p className="mt-5 text-sm leading-6 text-zinc-500">Select a finding to inspect its supporting passage.</p>}
              </div>
            </aside>
          </div>
        )}

        {tab === "Sources" && <section className="pt-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <h2 className="text-xl font-medium text-white">Source library</h2>
            <div className="flex gap-2">{(["all", "cited", "pinned"] as const).map(filter => <button type="button" key={filter}
              onClick={() => setSourceFilter(filter)} aria-pressed={sourceFilter === filter}
              className={`rounded-md border px-3 py-2 text-xs capitalize ${sourceFilter === filter ? "border-zinc-500 text-white" : "border-zinc-800 text-zinc-500"}`}>{filter}</button>)}</div>
          </div>
          <div className="mt-6 divide-y divide-zinc-800 border-y border-zinc-800">
            {result.sources.map((source, index) => ({ source, id: index + 1 }))
              .filter(({ id }) => sourceFilter === "all" || (sourceFilter === "cited" ? citedIds.has(id) : pins.includes(id)))
              .map(({ source, id }) => (
                <article key={id} className="flex items-start justify-between gap-5 py-5">
                  <div className="min-w-0">
                    <div className="text-xs text-zinc-500">[{id}] {sourceName(source)} · {demo ? "Sample document" : sourceLabels[source.content_status]}{citedIds.has(id) ? " · Cited" : ""}</div>
                    <div className="mt-2 text-sm leading-6"><SourceLink source={source} demo={demo}>{source.title}</SourceLink></div>
                    {source.content_error && <p className="mt-2 text-xs text-zinc-600">{source.content_error.replaceAll("_", " ")}</p>}
                  </div>
                  <button type="button" aria-pressed={pins.includes(id)} onClick={() => toggle(id, setPins)} className="shrink-0 text-xs text-zinc-400 hover:text-white">{pins.includes(id) ? "Pinned" : "Pin"}</button>
                </article>
              ))}
            {(sourceFilter === "pinned" && pins.length === 0 || sourceFilter === "cited" && citedIds.size === 0) && <p className="py-7 text-sm text-zinc-500">No {sourceFilter} sources yet.</p>}
          </div>
        </section>}

        {tab === "Activity" && <section className="pt-8">
          <h2 className="text-xl font-medium text-white">{demo ? "Illustrative activity" : "Research activity"}</h2>
          <div className="mt-7 space-y-5">
            {result.rounds.map(round => (
              <article key={round.round_number} className="rounded-lg border border-zinc-800 bg-[#111113] p-5">
                <div className="flex flex-wrap items-center justify-between gap-3"><h3 className="font-medium text-white">Round {round.round_number}</h3>
                  <span className="text-xs text-zinc-500">{round.new_sources} new · {round.total_sources} total · {round.extracted_articles} read</span></div>
                <ul className="mt-4 list-disc space-y-2 pl-5 text-sm text-zinc-300">{round.search_queries.map((query, index) => <li key={index}>{query}</li>)}</ul>
                {round.assessment && <p className="mt-4 text-sm leading-6 text-zinc-500">{round.assessment.summary}</p>}
                {round.revised_query && <p className="mt-3 text-xs text-zinc-500">Revised search: {round.revised_query}</p>}
              </article>
            ))}
          </div>
          <p className="mt-6 text-sm text-zinc-500">{demo ? "This example illustrates an activity trace; no articles were searched or processed." : `${result.sources_examined} articles examined for claims · ${result.rejected_claims} rejected · ${result.claim_extraction_failures} extraction failures`}</p>
        </section>}

        {tab === "Notes" && <section className="max-w-3xl pt-8">
          <h2 className="text-xl font-medium text-white">Investigation notes</h2>
          <p className="mt-2 text-sm text-zinc-500">Notes, bookmarks and pins are available during this investigation session.</p>
          <textarea value={draft} onChange={event => setDraft(event.target.value)}
            onKeyDown={event => { if ((event.metaKey || event.ctrlKey) && event.key === "Enter") addNote(); }}
            aria-label="Investigation note" placeholder="Write something you want to remember..." rows={4}
            className="mt-6 w-full resize-y rounded-md border border-zinc-800 bg-[#111113] p-4 text-sm leading-6 outline-none focus:border-zinc-500" />
          <div className="mt-3 flex justify-end"><button type="button" onClick={addNote} disabled={!draft.trim()}
            className="rounded-md border border-zinc-700 px-4 py-2 text-sm text-zinc-200 disabled:opacity-30">Add note</button></div>
          {notes.map(note => <article key={note.id} className="flex items-start justify-between gap-4 border-b border-zinc-800 py-5"><p className="whitespace-pre-wrap text-sm leading-6 text-zinc-300">{note.content}</p><button type="button" onClick={() => setNotes(current => current.filter(item => item.id !== note.id))} className="text-xs text-zinc-500 hover:text-white">Remove</button></article>)}
          <h3 className="mt-10 text-sm font-medium text-white">Bookmarked claims ({bookmarks.length})</h3>
          {result.claims.filter(claim => bookmarks.includes(claim.claim_id)).map(claim => <button type="button" key={claim.claim_id} onClick={() => { setTab("Findings"); setShowAllClaims(true); setSelectedId(claim.claim_id); }} className="block w-full border-b border-zinc-800 py-4 text-left text-sm text-zinc-300 hover:text-white">{claim.statement}</button>)}
          <h3 className="mt-8 text-sm font-medium text-white">Pinned sources ({pins.length})</h3>
          <button type="button" onClick={() => { setSourceFilter("pinned"); setTab("Sources"); }} className="mt-3 text-sm text-zinc-400 hover:text-white">View pinned sources</button>
        </section>}
      </div>
    </div>
  );
}
