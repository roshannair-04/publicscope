"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { BrandMark } from "./BrandMark";
import { LiveResearchWorkspace } from "@/components/workspace/LiveResearchWorkspace";
import { ResearchLanding } from "./ResearchLanding";
import { useLiveResearch } from "@/hooks/useLiveResearch";
import { useState } from "react";
import type { ResearchMode } from "@/lib/live-research";

export function LiveResearchExperience() {
  const { query, result, pending, error, progress, start, cancel, reset, restore } = useLiveResearch();
  const [mode, setMode] = useState<ResearchMode>("deep");

  const reduceMotion = useReducedMotion();
  const fade = { duration: reduceMotion ? 0 : 0.28 };

  return (
    <AnimatePresence mode="wait" initial={false}>
      {result ? (
        <motion.div key="result" initial={{ opacity: 0 }} animate={{ opacity: 1 }}
          exit={{ opacity: 0 }} transition={fade}>
          <LiveResearchWorkspace result={result} onNewInvestigation={reset} />
        </motion.div>
      ) : pending ? (
          <motion.section key="loading" role="status" aria-live="polite" initial={{ opacity: 0 }} animate={{ opacity: 1 }}
            exit={{ opacity: 0 }} transition={fade} className="relative z-10 flex min-h-screen items-center justify-center bg-black">
            <div className="flex w-full max-w-xl flex-col items-center px-6 text-center">
              <motion.div className="mb-12" aria-hidden="true"
                animate={reduceMotion ? { rotate: 0 } : { rotate: 360 }}
                transition={reduceMotion ? { duration: 0 } : { duration: 7, repeat: Infinity, ease: "linear" }}>
                <BrandMark className="h-14 w-14 text-zinc-300" active />
              </motion.div>
              <p className="text-2xl font-medium tracking-tight text-zinc-200">{query}</p>
              <div className="mt-5 flex items-center gap-3 text-sm text-zinc-400">
                <span className="h-1.5 w-1.5 motion-safe:animate-pulse rounded-full bg-[var(--accent)]" /> {progress.at(-1)?.message ?? "Connecting to research engine"}
              </div>
              <div className="mt-6 w-full max-w-md space-y-3 border-y border-zinc-800 py-4 text-left">
                {progress.slice(0,-1).slice(-4).map((event, i) => <div key={`${event.stage}-${i}`} className="flex gap-3 text-xs text-zinc-500"><span aria-hidden="true" className="text-[var(--accent)]">·</span><span>{event.message}</span></div>)}
                {progress.at(-1)?.queries?.map((query, i) => <p key={i} className="break-words text-xs text-zinc-400">{query}</p>)}
                {!progress.length && <p className="text-xs text-zinc-500">Waiting for the first backend event.</p>}
              </div>
              <div className="relative mt-8 h-px w-48 overflow-hidden bg-zinc-900">
                <motion.div className="absolute inset-y-0 w-16 bg-[var(--accent)]/70"
                  animate={reduceMotion ? { x: "4rem" } : { x: ["-4rem", "12rem"] }} transition={reduceMotion ? { duration: 0 } : { duration: 1.8, repeat: Infinity, ease: "linear" }} />
              </div>
              <button type="button" onClick={cancel} className="mt-7 text-sm text-zinc-500 hover:text-zinc-200">Cancel</button>
            </div>
          </motion.section>
      ) : (
        <motion.section key="home" initial={{ opacity: 0, y: reduceMotion ? 0 : 8 }} animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }} transition={fade} className="min-h-screen">
          <ResearchLanding initialQuery={query} mode={mode} onModeChange={setMode}
            onSubmit={start} onRestore={restore} error={error} />
        </motion.section>
      )}
    </AnimatePresence>
  );
}
