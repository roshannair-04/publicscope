import Link from "next/link";
import { ArrowRight, ArrowUpRight } from "lucide-react";
import { BrandMark } from "./BrandMark";
import { demoInvestigations } from "@/lib/demo-investigations";
import styles from "./ResearchLanding.module.css";

export default function HostedDemoLanding() {
  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="PublicScope home">
          <BrandMark className="h-9 w-9 shrink-0" active />
          <span className="display text-[23px]">PublicScope</span>
        </Link>
        <a href="https://github.com/roshannair-04/publicscope" target="_blank" rel="noopener noreferrer"
          className={styles.historyLink}>Source code <ArrowUpRight size={15} aria-hidden="true" /></a>
      </header>
      <div className={styles.content}>
        <div className={styles.hero}>
          <div className={styles.heroCopy}>
            <h1 className={styles.title}>Understand the story<br className={styles.desktopBreak} /> <span>behind the story.</span></h1>
            <p className={styles.subtitle}>PublicScope connects findings with their supporting evidence, so you can explore the sources and see what remains unanswered.</p>
          </div>
          <div className={styles.lens} aria-hidden="true">
            <div className={styles.lensGrid} />
            <div className={styles.lensCross} />
            <div className={styles.ringOuter} />
            <div className={styles.ringMiddle} />
            <div className={styles.ringInner} />
            <div className={styles.lensCore}><BrandMark className="h-20 w-20 text-zinc-100 sm:h-24 sm:w-24" active /></div>
            <span className={styles.pointOne} /><span className={styles.pointTwo} /><span className={styles.pointThree} />
          </div>
        </div>
        <section aria-labelledby="demo-heading" className={styles.composer}>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 id="demo-heading" className="text-xl font-medium text-zinc-100">Interactive demo</h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-zinc-400">Choose a fictional investigation to try the evidence inspector, summaries and report export. No live search or AI model runs here.</p>
            </div>
            <Link href="/demo/" className="inline-flex items-center gap-2 rounded-md border border-[#476647] px-3 py-2.5 text-sm font-medium text-[var(--accent)] hover:border-[var(--accent)]">Browse examples <ArrowRight size={16} aria-hidden="true" /></Link>
          </div>
          <div className="mt-6 grid gap-3 md:grid-cols-2">
            {demoInvestigations.map(item => (
              <Link key={item.id} href={`/demo/?example=${encodeURIComponent(item.id)}`}
                className="group flex flex-col gap-3 rounded-lg border border-[#303b31] bg-[#0c100d] p-5 transition-colors hover:border-[#709d6e] focus-visible:outline-[var(--accent)]">
                <span className="text-xs text-zinc-400">{item.topic} · Fictional example</span>
                <h3 className="flex-1 text-lg font-medium leading-snug text-white">{item.result.query}</h3>
                <span className="inline-flex items-center gap-2 text-sm font-medium text-[var(--accent)]">Investigate example <ArrowUpRight size={16} aria-hidden="true" /></span>
              </Link>
            ))}
          </div>
        </section>
        <div className="my-6 text-sm leading-6 text-zinc-400">
          Want to investigate your own question? <a className="underline decoration-zinc-500 underline-offset-4 hover:text-white" href="https://github.com/roshannair-04/publicscope" target="_blank" rel="noopener noreferrer">Run PublicScope locally from GitHub.</a>
        </div>
      </div>
      <footer className={styles.footer}><span>PublicScope · Local-first research</span><span>Public demo · Fictional evidence</span></footer>
    </main>
  );
}
