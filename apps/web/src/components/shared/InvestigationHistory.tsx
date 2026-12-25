"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { parseLiveReport, type LiveResearchResult } from "@/lib/live-research";

type Entry = { id: string; query: string; created_at: string; mode: string; coverage: string; claim_count: number };

function isEntry(value: unknown): value is Entry {
  return typeof value === "object" && value !== null && "id" in value && typeof value.id === "string" && "query" in value && typeof value.query === "string" && "created_at" in value && typeof value.created_at === "string" && "mode" in value && typeof value.mode === "string" && "coverage" in value && typeof value.coverage === "string" && "claim_count" in value && typeof value.claim_count === "number";
}

export function InvestigationHistory({ onOpen, expanded: controlled, onExpandedChange }: {
  onOpen: (result: LiveResearchResult) => void;
  expanded?: boolean;
  onExpandedChange?: (expanded: boolean) => void;
}) {
  const [localExpanded, setLocalExpanded] = useState(false);
  const expanded = controlled ?? localExpanded;
  const setExpanded = onExpandedChange ?? setLocalExpanded;
  const [entries, setEntries] = useState<Entry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  const load = useCallback(async (id?: string) => {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`/api/research/history${id ? `?id=${encodeURIComponent(id)}` : ""}`, { signal: controller.signal });
      if (!response.ok) throw new Error("Could not load saved investigations. Check that the backend is running.");
      const data: unknown = await response.json();
      if (controller.signal.aborted) return;
      if (id) onOpen(parseLiveReport(data));
      else if (Array.isArray(data) && data.every(isEntry)) setEntries(data);
      else throw new Error("Invalid history response.");
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Could not load history.");
    } finally {
      if (active.current === controller && !controller.signal.aborted) setLoading(false);
    }
  }, [onOpen]);

  useEffect(() => {
    if (expanded) void load();
    else { active.current?.abort(); setLoading(false); }
    return () => active.current?.abort();
  }, [expanded, load]);

  return <section className="w-full text-left">
    <button type="button" aria-expanded={expanded} aria-controls="history-list" onClick={() => setExpanded(!expanded)}
      className="flex w-full items-center justify-between rounded-lg border border-zinc-800 px-4 py-3 text-left text-sm font-medium text-zinc-300 hover:border-zinc-600 hover:text-white">
      <span>Saved investigations</span><span aria-hidden="true" className="text-lg text-zinc-400">{expanded ? "−" : "+"}</span></button>
    {expanded && <div id="history-list" className="mt-3 max-h-64 overflow-y-auto rounded-lg border border-zinc-800 bg-[#111113] p-3">
      {loading && <p role="status" className="p-3 text-xs text-zinc-400">Loading saved investigations…</p>}
      {error && <p role="alert" className="p-3 text-sm text-amber-300">{error}</p>}
      {!loading && !error && entries.length === 0 && <p className="p-3 text-sm text-zinc-500">Complete a new investigation to save your first report.</p>}
      {entries.map(entry => <button key={entry.id} type="button" disabled={loading} onClick={() => void load(entry.id)} className="block w-full border-b border-zinc-800 p-3 text-left last:border-0 hover:bg-zinc-900 disabled:opacity-50">
        <span className="block text-sm text-zinc-200">{entry.query}</span>
        <span className="mt-2 block text-xs capitalize text-zinc-500">{entry.mode} · {entry.coverage.replaceAll("_", " ")} · {entry.claim_count} claims · {new Date(entry.created_at).toLocaleString()}</span>
      </button>)}
    </div>}
  </section>;
}
