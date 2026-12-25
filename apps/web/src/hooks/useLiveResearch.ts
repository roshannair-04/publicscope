"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { type LiveResearchResult, type ResearchMode } from "@/lib/live-research";
import { consumeResearchStream, type ResearchProgress } from "@/lib/research-stream";

export function useLiveResearch() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<LiveResearchResult | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<ResearchProgress[]>([]);
  const current = useRef<AbortController | null>(null);

  const cancel = useCallback(() => {
    current.current?.abort();
    current.current = null;
    setPending(false);
  }, []);

  useEffect(() => () => current.current?.abort(), []);

  const start = useCallback(async (input: string, mode: ResearchMode = "deep") => {
    const question = input.trim();
    if (question.length < 5 || question.length > 500) {
      setError("Enter a research question between 5 and 500 characters.");
      return;
    }
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    setQuery(question);
    setResult(null);
    setError(null);
    setProgress([]);
    setPending(true);
    try {
      const response = await fetch("/api/research/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: question, mode }),
        signal: controller.signal,
      });
      if (!response.ok || !response.body) {
        const data = await response.json();
        throw new Error(typeof data.detail === "string" ? data.detail : "Research failed.");
      }
      const report = await consumeResearchStream(response.body, mode, event => {
        if (current.current === controller && !controller.signal.aborted) setProgress(old => [...old.slice(-5), event]);
      });
      if (current.current === controller && !controller.signal.aborted) setResult(report);
    } catch (cause) {
      if (current.current === controller && !controller.signal.aborted) {
        setError(cause instanceof Error ? cause.message : "Research failed.");
      }
    } finally {
      if (current.current === controller) {
        current.current = null;
        setPending(false);
      }
    }
  }, []);

  const reset = useCallback(() => {
    cancel();
    setQuery("");
    setResult(null);
    setError(null);
    setProgress([]);
  }, [cancel]);

  const restore = useCallback((saved: LiveResearchResult) => {
    cancel();
    setQuery(saved.query);
    setResult(saved);
    setError(null);
    setProgress([]);
  }, [cancel]);
  return { query, result, pending, error, progress, start, cancel, reset, restore };
}
