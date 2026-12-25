import { parseLiveReport, type LiveResearchResult, type ResearchClaim, type ResearchSource } from "./live-research";

type FixtureSource = { id: string; title: string; passage: string; finding: string };
type Fixture = {
  id: string;
  topic: string;
  question: string;
  summary: string;
  sources: FixtureSource[];
  gaps: string[];
  mode: "quick" | "deep";
};

const fixtures: Fixture[] = [
  {
    id: "electric-buses",
    topic: "Transport & energy",
    question: "Did Rivermere's electric bus pilot reduce operating energy costs?",
    summary: "The fictional pilot reports lower energy costs per kilometre, but the evidence does not establish lower total operating costs. Charging infrastructure and maintenance costs remain unmeasured.",
    mode: "quick",
    sources: [
      {
        id: "bus-pilot",
        title: "Rivermere transport pilot — sample operating log",
        passage: "During the fictional eight-week pilot, the electric buses recorded an average energy cost of 0.31 training credits per kilometre, compared with 0.48 credits for the diesel comparison group.",
        finding: "In the fictional eight-week comparison, electric buses had lower reported energy cost per kilometre than diesel buses.",
      },
      {
        id: "bus-budget",
        title: "Rivermere budget committee — sample cost note",
        passage: "The pilot's energy calculation excludes charger installation, depot modifications, battery replacement, financing, and scheduled maintenance. A full operating-cost assessment was not completed.",
        finding: "The sample accounts exclude infrastructure and maintenance expenses, so the energy savings cannot establish total cost savings.",
      },
      {
        id: "bus-operations",
        title: "Rivermere fleet planning — sample limitations note",
        passage: "Routes included in the pilot were selected for their relatively short distances and predictable turnaround times. No winter or long-distance service data were included.",
        finding: "The fictional pilot used short, predictable routes and did not test winter or long-distance operations.",
      },
    ],
    gaps: ["What are the lifetime maintenance, charging infrastructure, and battery replacement costs?", "Would the energy-cost gap persist on longer routes and in winter?"],
  },
  {
    id: "campus-library",
    topic: "Education & access",
    question: "Did the fictional Northbank campus benefit from later library opening hours?",
    summary: "The sample records show that later hours attracted evening visits and that surveyed students used the extra access. They support a limited conclusion about uptake, not an improvement in grades or academic outcomes.",
    mode: "deep",
    sources: [
      {
        id: "library-attendance",
        title: "Northbank campus library — sample visit ledger",
        passage: "Across four fictional trial weeks, the library logged 240 entries during the newly offered evening hours. Entry records count visits rather than unique students.",
        finding: "The fictional attendance ledger recorded 240 evening visits in four weeks, without identifying the number of unique students.",
      },
      {
        id: "library-survey",
        title: "Northbank student services — sample feedback note",
        passage: "Of 60 fictional survey responses, 42 respondents said they used the later closing time to study or access computers. The questionnaire was voluntary and did not measure grades or research outcomes.",
        finding: "Most respondents in this illustrative voluntary survey reported studying or using computers during extended hours, but it did not measure academic outcomes.",
      },
      {
        id: "library-staffing",
        title: "Northbank facilities — sample staffing note",
        passage: "The trial required additional evening staffing. The fictional campus had not yet estimated the annual cost of continuing the program.",
        finding: "The extended hours required additional staffing, and the fictional annual operating cost was not established.",
      },
    ],
    gaps: ["How representative were survey respondents of all students?", "What is the annual cost, and do the later hours improve academic outcomes?"],
  },
];

function makeReport(fixture: Fixture): LiveResearchResult {
  const sources: ResearchSource[] = fixture.sources.map(source => ({
    title: source.title,
    url: "/demo/sources/" + source.id + ".txt",
    article_url: "/demo/sources/" + source.id + ".txt",
    article_excerpt: source.passage,
    content_status: "extracted",
    content_error: null,
    search_query: fixture.question,
    snippet: source.passage,
  }));
  const claims: ResearchClaim[] = fixture.sources.map((source, i) => ({
    claim_id: i + 1, source_id: i + 1, statement: source.finding, evidence_quote: source.passage,
  }));
  const citations = sources.map((source, i) => ({ source_id: i + 1, title: source.title, url: source.url }));
  const limitations = [
    "Illustrative demo only: all organizations, records and measurements in this example are fictional.",
    "This report is hand-authored. No live search, model inference, or independent verification was performed.",
    "Counts and activity illustrate the interface and are not live benchmark measurements.",
  ];
  const markdown = [
    "# " + fixture.question,
    "**FICTIONAL DEMO — not a live investigation or factual report.**",
    "## Summary", fixture.summary,
    "## Findings", ...claims.map(claim => "- " + claim.statement + " [" + claim.source_id + "]"),
    "## Unresolved questions", ...fixture.gaps.map(gap => "- " + gap),
    "## Limitations", ...limitations.map(line => "- " + line),
    "## Sample sources", ...citations.map(c => "- [" + c.source_id + "] " + c.title + " (bundled file: " + c.url + ")"),
    "",
  ].join("\n\n");
  // Validate through the same parser used for live results. No API calls.
  return parseLiveReport({
    query: fixture.question,
    mode: fixture.mode,
    status: "round_limit",
    sources,
    claims,
    sources_examined: sources.length,
    rejected_claims: 0,
    claim_extraction_failures: 0,
    rounds: [{
      round_number: 1, search_queries: [fixture.question], new_sources: sources.length,
      total_sources: sources.length, extracted_articles: sources.length,
      revised_query: null, assessment: {
        sufficient: false, summary: "Illustrative activity only: this snapshot uses bundled documents, not a live query.",
        gaps: fixture.gaps,
      },
    }],
    report: {
      coverage: "partial", overview_claim_ids: claims.map(c => c.claim_id),
      synthesis: { text: fixture.summary, claim_ids: claims.map(c => c.claim_id) },
      findings: claims, citations, unresolved_questions: fixture.gaps, limitations, markdown,
    },
  });
}

export const demoInvestigations = fixtures.map(fixture => ({
  id: fixture.id, topic: fixture.topic, result: makeReport(fixture),
}));
