"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowRight, ArrowUpRight, Clock, Layers, Zap } from "lucide-react";
import { BrandMark } from "./BrandMark";
import { InvestigationHistory } from "./InvestigationHistory";
import type { LiveResearchResult, ResearchMode } from "@/lib/live-research";
import styles from "./ResearchLanding.module.css";

const prompts = [
  { label: "AI chip competition", query: "How is Nvidia's dominance in AI chips being challenged?" },
  { label: "Space exploration", query: "What are the recent developments in reusable launch vehicles?" },
  { label: "Clean energy", query: "What is driving the adoption of grid-scale battery storage?" },
] as const;

type Props = {
  initialQuery: string;
  mode: ResearchMode;
  onModeChange: (mode: ResearchMode) => void;
  onSubmit: (query: string, mode: ResearchMode) => void;
  onRestore: (result: LiveResearchResult) => void;
  error: string | null;
};

export function ResearchLanding({ initialQuery, mode, onModeChange, onSubmit, onRestore, error }: Props) {
  const [query, setQuery] = useState(initialQuery);
  const input = useRef<HTMLTextAreaElement>(null);
  const history = useRef<HTMLDivElement>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const valid = query.trim().length >= 5 && query.trim().length <= 500;

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      const target = event.target;
      const editing = target instanceof HTMLElement &&
        (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));
      if ((event.key === "/" && !editing) || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")) {
        event.preventDefault();
        input.current?.focus();
      }
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (valid) onSubmit(query.trim(), mode);
  }

  function openHistory() {
    setHistoryOpen(open => !open);
    if (!historyOpen) history.current?.scrollIntoView({ block: "nearest", behavior: "instant" });
  }

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="PublicScope home">
          <BrandMark className="h-9 w-9 shrink-0" active />
          <span className="display text-[23px]">PublicScope</span>
        </Link>
        <div className="flex flex-wrap items-center justify-end gap-2 sm:gap-3">
        <Link href="/demo" className="inline-flex items-center gap-1 rounded-md border border-[#476647] px-3 py-2 text-xs font-medium text-[var(--accent)] hover:border-[var(--accent)] sm:text-sm">Try demo <ArrowUpRight size={14} aria-hidden="true" /></Link>
        <button type="button" className={styles.historyLink} aria-expanded={historyOpen}
          aria-controls="saved-investigations" onClick={openHistory}>
          <Clock size={16} aria-hidden="true" />
          <span>Saved investigations</span>
          <ArrowUpRight className={styles.historyArrow} size={15} aria-hidden="true" />
        </button>
        </div>
      </header>

      <div className={styles.content}>
        <div className={styles.hero}>
          <div className={styles.heroCopy}>
            <h1 className={styles.title}>Understand the story<br className={styles.desktopBreak} /> <span>behind the story.</span></h1>
            <p className={styles.subtitle}>Investigate public questions with AI. Read the findings, inspect the original evidence, and see what remains unanswered.</p>
          </div>
          <div className={styles.lens} aria-hidden="true">
            <div className={styles.lensGrid} />
            <div className={styles.lensCross} />
            <div className={styles.ringOuter} />
            <div className={styles.ringMiddle} />
            <div className={styles.ringInner} />
            <div className={styles.lensCore}>
              <BrandMark className="h-20 w-20 text-zinc-100 sm:h-24 sm:w-24" active />
            </div>
            <span className={styles.pointOne} />
            <span className={styles.pointTwo} />
            <span className={styles.pointThree} />
          </div>
        </div>

        <section aria-label="Start an investigation" className={styles.searchSection}>
          <form className={styles.composer} onSubmit={submit}>
            <label htmlFor="research-query" className={styles.label}>What do you want to investigate?</label>
            <textarea id="research-query" ref={input} value={query} maxLength={500} rows={2}
              placeholder="Ask a question about a company, event, or public claim…"
              onChange={event => setQuery(event.target.value)}
              onKeyDown={event => {
                if (event.key === "Escape") { event.preventDefault(); setQuery(""); }
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  if (valid) event.currentTarget.form?.requestSubmit();
                }
              }}
              className={styles.input} aria-describedby="research-mode-hint" />
            <div className={styles.composerFooter}>
              <div className={styles.modeGroup} role="group" aria-label="Research mode">
                <button type="button" aria-pressed={mode === "quick"} onClick={() => onModeChange("quick")}>
                  <Zap size={16} aria-hidden="true" /> Quick
                </button>
                <button type="button" aria-pressed={mode === "deep"} onClick={() => onModeChange("deep")}>
                  <Layers size={16} aria-hidden="true" /> Deep
                </button>
              </div>
              <span className={styles.keyHint}>{query.length > 450 ? `${query.length}/500` : "Enter to search"}</span>
              <button type="submit" disabled={!valid} className={styles.submit}>
                Investigate <ArrowRight size={18} aria-hidden="true" />
              </button>
            </div>
          </form>
          <div className={styles.searchMeta}>
            <p id="research-mode-hint">{mode === "quick" ? "One round · up to four article retrieval attempts" : "Up to three rounds · broader evidence and follow-up searches"}</p>
            <span className={styles.shortcut}><kbd>⌘K</kbd> Focus search</span>
          </div>
          {error && <div role="alert" className={styles.error}>
            <span>{error}</span>
            {valid && <button type="button" onClick={() => onSubmit(query.trim(), mode)}>Retry</button>}
          </div>}
          <div className={styles.suggestions}>
            <span>Explore a question</span>
            <div className={styles.suggestionList}>
              {prompts.map(prompt => <button key={prompt.label} type="button" onClick={() => {
                setQuery(prompt.query);
                input.current?.focus();
              }}>{prompt.label} <ArrowUpRight size={14} aria-hidden="true" /></button>)}
            </div>
          </div>
        </section>

        <div id="saved-investigations" ref={history} className={styles.saved}>
          <InvestigationHistory onOpen={onRestore} expanded={historyOpen} onExpandedChange={setHistoryOpen} />
        </div>
      </div>
      <footer className={styles.footer}>
        <span>Local-first research · AI-generated findings</span>
      </footer>
    </div>
  );
}
