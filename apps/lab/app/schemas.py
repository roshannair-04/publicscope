from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class ResearchRequest(BaseModel):
    query: str = Field(min_length=5, max_length=500)


class ReportRequest(ResearchRequest):
    mode: Literal["quick", "deep"] = "deep"


class ResearchPlan(BaseModel):
    question: str
    search_queries: list[str] = Field(min_length=1, max_length=3)


class Source(BaseModel):
    title: str
    url: HttpUrl
    snippet: str
    search_query: str
    article_url: HttpUrl | None = None
    article_excerpt: str = ""
    content_status: Literal["not_attempted", "extracted", "unavailable"] = "not_attempted"
    content_error: str | None = None


class ResearchResponse(BaseModel):
    query: str
    status: str
    plan: ResearchPlan
    sources: list[Source]


class HealthResponse(BaseModel):
    status: str
    service: str


class LLMHealthResponse(BaseModel):
    status: str
    provider: str
    model: str


class EvidenceAssessment(BaseModel):
    sufficient: bool
    summary: str = Field(min_length=1, max_length=700)
    gaps: list[str] = Field(max_length=5)
    relevant_source_ids: list[int] = Field(max_length=20)
    follow_up_query: str = Field(max_length=200)


class ResearchRound(BaseModel):
    round_number: int
    search_queries: list[str]
    new_sources: int
    total_sources: int
    extracted_articles: int = 0
    revised_query: str | None = None
    assessment: EvidenceAssessment | None = None


class AgentResearchResponse(BaseModel):
    query: str
    status: Literal["sufficient", "round_limit", "no_new_sources", "no_novel_query"]
    rounds: list[ResearchRound]
    sources: list[Source]


class EvidenceClaim(BaseModel):
    claim_id: int = Field(ge=1)
    source_id: int = Field(ge=1)
    statement: str
    evidence_quote: str


class ReportCitation(BaseModel):
    source_id: int
    title: str
    url: HttpUrl


class ReportSynthesis(BaseModel):
    text: str = Field(min_length=20, max_length=450)
    claim_ids: list[int] = Field(min_length=1, max_length=6)


class ResearchReport(BaseModel):
    coverage: Literal["sufficient", "partial", "no_evidence"]
    overview_claim_ids: list[int] = Field(default_factory=list, max_length=3)
    synthesis: ReportSynthesis | None = None
    findings: list[EvidenceClaim]
    citations: list[ReportCitation]
    unresolved_questions: list[str]
    limitations: list[str]
    markdown: str


class ModelTiming(BaseModel):
    wall_ms: float
    load_ms: float | None = None
    prompt_eval_ms: float | None = None
    generation_ms: float | None = None
    prompt_tokens: int | None = None
    generated_tokens: int | None = None


class ResearchPerformance(BaseModel):
    total_ms: float
    stages_ms: dict[str, float]
    model_calls: list[ModelTiming]


class AgentReportResponse(AgentResearchResponse):
    mode: Literal["quick", "deep"] = "deep"
    investigation_id: str | None = None
    created_at: str | None = None
    article_cache_hits: int = 0
    claims: list[EvidenceClaim]
    sources_examined: int
    rejected_claims: int
    claim_extraction_failures: int
    duplicate_sources: int = 0
    omitted_sources: int = 0
    irrelevant_sources: int = 0
    report: ResearchReport
    performance: ResearchPerformance | None = None
