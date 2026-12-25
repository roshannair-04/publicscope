"""Compose a deterministic report using source-linked claims."""
import html
import re
from typing import Literal

from app.agent.claims import ClaimEvidenceEvaluator
from app.schemas import (
    AgentReportResponse, AgentResearchResponse, EvidenceClaim, ReportCitation, ResearchReport,
)


def markdown_text(value: str) -> str:
    text = html.escape(" ".join(value.split()), quote=False)
    return re.sub(r"([\\`*_\[\]#|])", r"\\\1", text)


def select_overview(findings: list[EvidenceClaim], research: AgentResearchResponse) -> list[EvidenceClaim]:
    """Select up to three existing findings; never synthesize unsupported text."""
    seen_statements, seen_publishers = set(), set()
    diverse, remainder = [], []
    for claim in findings:
        key = " ".join(claim.statement.casefold().split()).rstrip(".!?")
        if key in seen_statements:
            continue
        seen_statements.add(key)
        publisher = ClaimEvidenceEvaluator._publisher(research.sources[claim.source_id - 1])
        if publisher not in seen_publishers:
            diverse.append(claim)
            seen_publishers.add(publisher)
        else:
            remainder.append(claim)
    return (diverse + remainder)[:3]


def build_report(
    research: AgentResearchResponse, evaluator: ClaimEvidenceEvaluator,
    *, mode: Literal["quick", "deep"] = "deep",
) -> AgentReportResponse:
    all_claims = evaluator.claims
    by_id = {claim.claim_id: claim for claim in all_claims}
    findings = [
        by_id[i] for i in evaluator.relevant_claim_ids if i in by_id
    ] or list(all_claims)
    source_ids = list(dict.fromkeys(claim.source_id for claim in findings))
    citations = [
        ReportCitation(
            source_id=i,
            title=research.sources[i - 1].title,
            url=research.sources[i - 1].article_url or research.sources[i - 1].url,
        )
        for i in source_ids
    ]
    by_source = {citation.source_id: citation for citation in citations}
    overview = select_overview(findings, research)
    synthesis = evaluator.synthesis
    if synthesis and not set(synthesis.claim_ids) <= {claim.claim_id for claim in findings}:
        synthesis = None
    last_assessment = next(
        (step.assessment for step in reversed(research.rounds) if step.assessment), None
    )
    if not findings:
        coverage = "no_evidence"
    elif research.status == "sufficient":
        coverage = "sufficient"
    else:
        coverage = "partial"
    gaps = list(last_assessment.gaps) if last_assessment else []
    if coverage != "sufficient" and not gaps:
        gaps = ["The collected evidence did not establish a sufficient answer."]
    limitations = [
        "Claims are model-generated paraphrases linked to exact passages selected from retrieved "
        "article excerpts. A linked passage does not establish truth or entailment.",
        "Publisher independence, source reliability and contradictions have not been independently verified.",
    ]
    if mode == "quick":
        limitations.append("Quick research is limited to one round, eight search results and four article retrieval attempts. Use Deep research for broader coverage.")
    unavailable = sum(s.content_status != "extracted" for s in research.sources)
    if unavailable:
        limitations.append(f"{unavailable} search results had no extracted article text and were excluded from claims.")
    if evaluator.extraction_failures:
        limitations.append(
            f"Claim extraction returned invalid output for {evaluator.extraction_failures} article inputs."
        )
    if evaluator.rejected_claims:
        limitations.append(f"{evaluator.rejected_claims} candidate claims failed source or passage validation.")
    if evaluator.duplicate_sources:
        limitations.append(f"{evaluator.duplicate_sources} duplicate article inputs were skipped during claim extraction.")
    if evaluator.omitted_sources:
        limitations.append(f"Model output omitted valid source IDs for {evaluator.omitted_sources} article inputs.")
    if evaluator.irrelevant_sources:
        limitations.append(f"The model marked {evaluator.irrelevant_sources} examined article inputs as irrelevant.")
    without_claims = len(evaluator.examined) - evaluator.duplicate_sources - len({claim.source_id for claim in all_claims})
    if without_claims:
        limitations.append(f"{without_claims} examined articles did not yield an accepted claim.")
    if all_claims and not evaluator.relevant_claim_ids:
        limitations.append("Coverage assessment did not identify a validated set of relevant claims; "
                           "the report displays candidate findings.")
    if len(all_claims) > len(findings):
        limitations.append("Additional extracted claims are available in the structured response.")

    lines = [
        "# " + markdown_text(research.query),
        "",
        f"**Research mode:** {mode.title()}",
        "",
        "**Evidence coverage:** " + {
            "sufficient": "Sufficient for a qualified answer",
            "partial": "Partial findings; unresolved questions remain",
            "no_evidence": "No usable source-linked claims",
        }[coverage],
        "",
    ]
    if synthesis:
        references = list(dict.fromkeys(by_source[by_id[i].source_id].source_id for i in synthesis.claim_ids))
        links = " ".join(f"[{i}](<{by_source[i].url}>)" for i in references)
        lines.extend(["## Research summary", "", "Model-generated synthesis; citation IDs checked, factual support not independently verified.", "",
                      f"{markdown_text(synthesis.text)} {links}", ""])
    if overview:
        lines.extend(["## Evidence overview", "", "Selected extracted claims; not independently verified.", ""])
        for claim in overview:
            citation = by_source[claim.source_id]
            lines.append(f"- {markdown_text(claim.statement)} [{citation.source_id}](<{citation.url}>)")
        lines.append("")
    lines.extend(["## Candidate findings" if all_claims and not evaluator.relevant_claim_ids else "## Key findings", ""])
    for claim in findings:
        citation = by_source[claim.source_id]
        lines.append(
            f"- {markdown_text(claim.statement)} "
            f"[{citation.source_id}](<{citation.url}>)"
        )
    if not findings:
        lines.append("No supported findings could be produced from the retrieved excerpts.")
    if gaps:
        lines.extend(["", "## Unresolved questions", ""])
        lines.extend("- " + markdown_text(gap) for gap in gaps)
    lines.extend(["", "## Limitations", ""])
    lines.extend("- " + markdown_text(item) for item in limitations)
    if citations:
        lines.extend(["", "## Sources", ""])
        lines.extend(
            f"- [{citation.source_id}] [{markdown_text(citation.title)}](<{citation.url}>)"
            for citation in citations
        )
    return AgentReportResponse(
        **research.model_dump(),
        mode=mode,
        claims=all_claims,
        sources_examined=len(evaluator.examined) - evaluator.duplicate_sources,
        duplicate_sources=evaluator.duplicate_sources,
        omitted_sources=evaluator.omitted_sources,
        irrelevant_sources=evaluator.irrelevant_sources,
        rejected_claims=evaluator.rejected_claims,
        claim_extraction_failures=evaluator.extraction_failures,
        report=ResearchReport(
            coverage=coverage,
            overview_claim_ids=[claim.claim_id for claim in overview],
            synthesis=synthesis,
            findings=findings,
            citations=citations,
            unresolved_questions=gaps,
            limitations=limitations,
            markdown="\n".join(lines),
        ),
    )
