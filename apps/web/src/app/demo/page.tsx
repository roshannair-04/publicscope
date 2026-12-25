"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { BrandMark } from "@/components/shared/BrandMark";
import { LiveResearchWorkspace } from "@/components/workspace/LiveResearchWorkspace";
import { demoInvestigations } from "@/lib/demo-investigations";

export default function DemoPage() {
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  // Public landing cards open an allowlisted bundled example by ID.
  useEffect(() => {
    const example = new URLSearchParams(window.location.search).get("example");
    if (demoInvestigations.some(item => item.id === example)) setSelected(example);
  }, []);
  const current = demoInvestigations.find(item => item.id === selected);
  if (current) return <LiveResearchWorkspace key={current.id} demo result={current.result} onNewInvestigation={() => setSelected(null)} />;
  const normalized = filter.trim().toLowerCase();
  const examples = demoInvestigations.filter(item => (item.topic + " " + item.result.query).toLowerCase().includes(normalized));

  return <main className="min-h-screen bg-[#090c0b] text-zinc-100">
    <header className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 border-b border-zinc-800 px-5 py-5 sm:px-10">
      <Link href="/" className="flex items-center gap-2" aria-label="PublicScope home">
        <BrandMark className="h-9 w-9" active /><span className="display text-xl">PublicScope</span>
      </Link>
      {process.env.NEXT_PUBLIC_PUBLICSCOPE_DEMO_ONLY === "1" ? (
        <a href="https://github.com/roshannair-04/publicscope" target="_blank" rel="noopener noreferrer" className="rounded-lg border border-zinc-700 px-3 py-2 text-sm text-zinc-300 hover:border-zinc-400">Source code & local setup ↗</a>
      ) : (
        <Link href="/" className="rounded-lg border border-zinc-700 px-3 py-2 text-sm text-zinc-300 hover:border-zinc-400">Live research ↗</Link>
      )}
    </header>
    <div className="mx-auto max-w-6xl px-5 py-12 sm:px-10 sm:py-16">
      <p className="mb-3 text-sm font-medium text-[var(--accent)]">Interactive demo</p>
      <h1 className="display max-w-3xl text-4xl leading-tight sm:text-6xl">Explore the evidence for yourself.</h1>
      <p className="mt-5 max-w-2xl text-base leading-7 text-zinc-400">Choose a fictional investigation and inspect its findings, citations and unresolved questions. No backend, model or live search runs in this mode.</p>
      <div className="mt-8 max-w-md">
        <label htmlFor="demo-filter" className="block text-sm font-medium text-zinc-300">Find a sample investigation</label>
        <input id="demo-filter" value={filter} onChange={event => setFilter(event.target.value)} placeholder="Filter by topic or question…" className="mt-2 w-full rounded-lg border border-zinc-700 bg-[#131915] px-4 py-3 text-sm outline-none focus:border-[var(--accent)]" />
      </div>
      <div className="mt-7 grid gap-4 md:grid-cols-2">
        {examples.map(item => <article key={item.id} className="flex flex-col rounded-xl border border-zinc-800 bg-[#121815] p-6">
          <p className="text-xs text-zinc-400">{item.topic} · Fictional example</p>
          <h2 className="mt-4 text-xl font-medium leading-snug text-white">{item.result.query}</h2>
          <p className="mt-4 flex-1 text-sm leading-6 text-zinc-400">{item.result.report.synthesis?.text}</p>
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-zinc-800 pt-4">
            <span className="text-xs text-zinc-400">{item.result.sources.length} bundled sources</span>
            <button type="button" onClick={() => setSelected(item.id)} className="inline-flex items-center gap-2 rounded-md bg-[var(--accent)] px-4 py-2.5 text-sm font-semibold text-[#0b170b] hover:brightness-110">Open example <ArrowRight size={16} aria-hidden="true" /></button>
          </div>
        </article>)}
        {!examples.length && <p className="text-sm text-zinc-400">No examples match your search.</p>}
      </div>
      <p className="mt-7 text-sm text-zinc-500">These documents and measurements are hand-authored illustrations, not news, independent evidence, or recorded performance.</p>
    </div>
  </main>;
}
