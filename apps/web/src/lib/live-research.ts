export type Coverage = "sufficient" | "partial" | "no_evidence";
export type ResearchMode = "quick" | "deep";

export interface ResearchSource {
  title: string;
  url: string;
  article_url: string | null;
  article_excerpt: string;
  content_status: "not_attempted" | "extracted" | "unavailable";
  content_error: string | null;
  search_query: string;
  snippet: string;
}

export interface ResearchClaim {
  claim_id: number;
  source_id: number;
  statement: string;
  evidence_quote: string;
}

export interface ResearchRound {
  round_number: number;
  search_queries: string[];
  new_sources: number;
  total_sources: number;
  extracted_articles: number;
  revised_query: string | null;
  assessment: { sufficient: boolean; summary: string; gaps: string[] } | null;
}

export interface ReportCitation {
  source_id: number;
  title: string;
  url: string;
}

export interface LiveResearchResult {
  query: string;
  investigation_id?: string | null;
  created_at?: string | null;
  article_cache_hits?: number;
  mode?: ResearchMode;
  performance?: { total_ms: number } | null;
  status: "sufficient" | "round_limit" | "no_new_sources" | "no_novel_query";
  rounds: ResearchRound[];
  sources: ResearchSource[];
  claims: ResearchClaim[];
  sources_examined: number;
  rejected_claims: number;
  claim_extraction_failures: number;
  report: {
    coverage: Coverage;
    overview_claim_ids?: number[];
    synthesis?: { text: string; claim_ids: number[] } | null;
    findings: ResearchClaim[];
    citations: ReportCitation[];
    unresolved_questions: string[];
    limitations: string[];
    markdown: string;
  };
}

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const string = (value: unknown): value is string => typeof value === "string";
const count = (value: unknown): value is number =>
  typeof value === "number" && Number.isInteger(value) && value >= 0;
const strings = (value: unknown): value is string[] => Array.isArray(value) && value.every(string);

export function safeHttpUrl(value: string): string | null {
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol) && !url.username && !url.password
      ? url.href : null;
  } catch {
    return null;
  }
}

export function publisherName(source: ResearchSource): string {
  try {
    return new URL(source.article_url ?? source.url).hostname.replace(/^www\./, "");
  } catch {
    return "Unknown publisher";
  }
}

export function parseLiveReport(value: unknown): LiveResearchResult {
  const invalid = () => { throw new Error("The research backend returned an invalid report."); };
  if (!object(value) || !string(value.query) ||
      (value.investigation_id != null && !string(value.investigation_id)) ||
      (value.created_at != null && !string(value.created_at)) ||
      (value.article_cache_hits !== undefined && !count(value.article_cache_hits)) ||
      (value.mode !== undefined && value.mode !== "quick" && value.mode !== "deep") ||
      (value.performance != null && (!object(value.performance) || typeof value.performance.total_ms !== "number" || !Number.isFinite(value.performance.total_ms) || value.performance.total_ms < 0)) ||
      !["sufficient", "round_limit", "no_new_sources", "no_novel_query"].includes(String(value.status)) ||
      !Array.isArray(value.sources) || !Array.isArray(value.claims) || !Array.isArray(value.rounds) ||
      !count(value.sources_examined) || !count(value.rejected_claims) ||
      !count(value.claim_extraction_failures) || !object(value.report)) return invalid();

  const sources = value.sources;
  const claimOkay = (claim: unknown): boolean =>
    object(claim) && count(claim.claim_id) && claim.claim_id > 0 &&
    count(claim.source_id) && claim.source_id >= 1 && claim.source_id <= sources.length &&
    string(claim.statement) && string(claim.evidence_quote);
  if (!sources.every(s => object(s) && string(s.title) && string(s.url) &&
      (s.article_url === null || string(s.article_url)) && string(s.article_excerpt) &&
      string(s.snippet) && string(s.search_query) &&
      (s.content_error === null || string(s.content_error)) &&
      ["not_attempted", "extracted", "unavailable"].includes(String(s.content_status))) ||
      !value.claims.every(claimOkay) ||
      !value.rounds.every(r => object(r) && count(r.round_number) && strings(r.search_queries) &&
        count(r.new_sources) && count(r.total_sources) && count(r.extracted_articles) &&
        (r.revised_query === null || string(r.revised_query)) &&
        (r.assessment === null || (object(r.assessment) &&
          typeof r.assessment.sufficient === "boolean" && string(r.assessment.summary) && strings(r.assessment.gaps))))) {
    return invalid();
  }
  const report = value.report;
  if (!["sufficient", "partial", "no_evidence"].includes(String(report.coverage)) ||
      !Array.isArray(report.findings) || !report.findings.every(claimOkay) ||
      !Array.isArray(report.citations) || !report.citations.every(c =>
        object(c) && count(c.source_id) && c.source_id > 0 && c.source_id <= sources.length &&
        string(c.title) && string(c.url)) ||
      !strings(report.unresolved_questions) || !strings(report.limitations) || !string(report.markdown)) {
    return invalid();
  }
  if (report.overview_claim_ids !== undefined) {
    const ids = new Set(report.findings.map(finding => (finding as ResearchClaim).claim_id));
    if (!Array.isArray(report.overview_claim_ids) || report.overview_claim_ids.length > 3 || !report.overview_claim_ids.every(id => count(id) && ids.has(id))) return invalid();
  }
  if (report.synthesis != null) {
    const ids = new Set(report.findings.map(finding => (finding as ResearchClaim).claim_id));
    const synthesis = report.synthesis;
    if (!object(synthesis) || !string(synthesis.text) || synthesis.text.length < 20 || synthesis.text.length > 450 ||
        !Array.isArray(synthesis.claim_ids) || synthesis.claim_ids.length < 1 || synthesis.claim_ids.length > 6 ||
        !synthesis.claim_ids.every(id => count(id) && ids.has(id))) return invalid();
  }
  return value as unknown as LiveResearchResult;
}
