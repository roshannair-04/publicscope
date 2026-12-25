import json
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.agent.claims import ClaimEvidenceEvaluator, claim_selection_schema
from app.agent.orchestrator import ResearchAgent
from app.agent.report import build_report
from app.llm.ollama import OllamaClient
from app.main import app
from app.schemas import Source
from app.services.search import WebSearchService


def article(number, *, domain=None, readable=True):
    text = (
        f"Manufacturer {number} introduced a custom accelerator for machine learning workloads. "
        "The company aims to reduce reliance on existing suppliers and improve compatibility."
    )
    return Source(
        title=f"Accelerator report {number}",
        url=f"https://example.com/search/{number}",
        snippet="A new accelerator announcement",
        search_query="AI accelerators",
        article_url=f"https://{domain or f'publisher-{number}.com'}/report/{number}" if readable else None,
        article_excerpt=text if readable else "",
        content_status="extracted" if readable else "unavailable",
    )


def candidate(number, **overrides):
    return {
        "source_id": number,
        "statement": f"Manufacturer {number} introduced a custom accelerator.",
        "span_id": 1,
        **overrides,
    }


def claim_batch(*candidates):
    return json.dumps({f"source_{candidate['source_id']}": {k: v for k, v in candidate.items() if k != "source_id"} for candidate in candidates})


def test_schema_requires_every_supplied_source_with_its_own_span_ids():
    schema = claim_selection_schema({4: {1: "first", 2: "second"}, 9: {1: "third"}})
    assert schema["required"] == ["source_4", "source_9"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["source_4"]["properties"]["span_id"]["enum"] == [0, 1, 2]
    assert schema["properties"]["source_9"]["properties"]["span_id"]["enum"] == [0, 1]


@pytest.mark.asyncio
async def test_every_source_has_its_own_decision():
    agent, evaluator, llm = components([[article(1), article(2), article(3)]], [
        claim_batch(candidate(1), candidate(2, span_id=0, statement=""), candidate(3)), coverage([1, 2]),
    ])
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.omitted_sources == 0
    assert result.irrelevant_sources == 1
    assert [claim.source_id for claim in result.claims] == [1, 3]
    assert llm.complete.await_args_list[0].kwargs["schema"]["required"] == ["source_1", "source_2", "source_3"]


def coverage(ids, sufficient=True, follow_up=""):
    return json.dumps({
        "sufficient": sufficient,
        "summary": "The source-linked claims address accelerator competition.",
        "gaps": [] if sufficient else ["Adoption and market impact remain unclear."],
        "relevant_claim_ids": ids,
        "follow_up_query": follow_up,
    })


def components(batches, replies):
    search = WebSearchService()
    search.search_many = AsyncMock(side_effect=batches)
    llm = OllamaClient("http://localhost:11434", "test-model")
    llm.complete = AsyncMock(side_effect=replies)
    evaluator = ClaimEvidenceEvaluator(llm)
    return ResearchAgent(search, evaluator), evaluator, llm


@pytest.mark.asyncio
async def test_report_has_validated_citations_and_quote():
    agent, evaluator, _ = components(
        [[article(1), article(2)]],
        [claim_batch(candidate(1), candidate(2)), coverage([1, 2])],
    )
    result = build_report(await agent.run("How are AI chips being challenged?"), evaluator)
    assert result.status == "sufficient"
    assert result.report.coverage == "sufficient"
    assert len(result.report.findings) == 2
    assert result.report.citations[0].url == result.sources[0].article_url
    assert "[1](<https://publisher-1.com/report/1>)" in result.report.markdown
    assert result.report.findings[0].evidence_quote in result.sources[0].article_excerpt
    assert result.sources_examined == 2
    assert result.report.overview_claim_ids == [1, 2]
    assert "## Evidence overview" in result.report.markdown


@pytest.mark.asyncio
async def test_partial_report_at_round_limit_and_no_duplicate_extraction():
    agent, evaluator, llm = components(
        [[article(1)], [article(1), article(2)], [article(3)]],
        [claim_batch(candidate(1)), coverage([1], False, "GPU alternatives"),
         claim_batch(candidate(2)), coverage([1, 2], False, "customer adoption"),
         claim_batch(candidate(3)), coverage([1, 2, 3], False, "market share")],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.status == "round_limit"
    assert result.report.coverage == "partial"
    assert len(result.claims) == 3
    assert result.sources_examined == 3
    assert len(result.report.citations) == 3
    assert "Adoption and market impact" in result.report.markdown
    assert llm.complete.await_count == 6
    assert '"source_id": 1' not in llm.complete.await_args_list[2].args[0]


@pytest.mark.asyncio
async def test_passage_must_belong_to_correct_article():
    agent, evaluator, _ = components(
        [[article(1), article(2), article(3)]],
        [claim_batch(candidate(1), candidate(2, span_id=99),
                     candidate(42)), coverage([1], False), '{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.rejected_claims == 2
    assert len(result.claims) == 1
    assert result.report.coverage == "partial"
    assert len(result.report.citations) == 1


@pytest.mark.asyncio
async def test_selected_passage_is_copied_from_source():
    agent, evaluator, _ = components(
        [[article(1), article(2)]],
        [claim_batch(candidate(1, span_id=2), candidate(2)), coverage([1, 2])],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.claims[0].evidence_quote.startswith("The company aims")
    assert result.claims[0].evidence_quote in result.sources[0].article_excerpt


@pytest.mark.asyncio
async def test_placeholder_gap_is_not_reported_as_fact():
    placeholder = json.dumps({
        "sufficient": False, "summary": "The summary is provided to give context.",
        "gaps": ["claim_id_6", "blocking_gap"], "relevant_claim_ids": [1, 2],
        "follow_up_query": "",
    })
    agent, evaluator, _ = components(
        [[article(1), article(2)]],
        [claim_batch(candidate(1), candidate(2)), placeholder, '{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.coverage == "partial"
    assert "claim_id_6" not in result.report.unresolved_questions
    assert "specific remaining evidence gap" in result.report.markdown
    assert result.rounds[0].assessment.summary.startswith("Coverage assessment selected 2")


@pytest.mark.asyncio
async def test_headline_only_sources_do_not_generate_claims():
    agent, evaluator, llm = components(
        [[article(1, readable=False)]], ['{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.coverage == "no_evidence"
    assert result.report.findings == []
    assert result.report.citations == []
    assert result.report.overview_claim_ids == []
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_overview_only_selects_findings_and_prefers_distinct_publishers():
    a, b, c = article(1, domain="example.com"), article(2, domain="a.example.com"), article(3)
    agent, evaluator, _ = components([[a, b, c], [article(4), article(5)]], [
        claim_batch(candidate(1), candidate(2), candidate(3)), coverage([1, 2, 3], False, "new search"),
        claim_batch(candidate(4), candidate(5)), coverage([1, 2, 3, 4]),
    ])
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.overview_claim_ids == [1, 3, 4]
    assert set(result.report.overview_claim_ids) <= {c.claim_id for c in result.report.findings}


@pytest.mark.asyncio
async def test_invalid_extraction_does_not_invent_claims():
    agent, evaluator, _ = components(
        [[article(1)], [article(2)]],
        ["invalid json", '{"query":"new evidence"}',
         claim_batch(candidate(2)), coverage([1], False), '{"query":""}'],
    )
    # No claim found from the first input. A later readable source still works.
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.claim_extraction_failures == 1
    assert len(result.claims) == 1
    assert result.claims[0].source_id == 2
    assert result.report.coverage == "partial"


@pytest.mark.asyncio
async def test_same_publisher_cannot_establish_sufficiency():
    agent, evaluator, _ = components(
        [[article(1, domain="a.example.com"), article(2, domain="b.example.com")]],
        [claim_batch(candidate(1), candidate(2)), coverage([1, 2]), '{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.coverage == "partial"


@pytest.mark.asyncio
async def test_coverage_with_unknown_claim_id_cannot_pass():
    agent, evaluator, _ = components(
        [[article(1), article(2)]],
        [claim_batch(candidate(1), candidate(2)), coverage([1, 2, 99]), '{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.coverage == "partial"
    assert {claim.claim_id for claim in result.report.findings} == {1, 2}


@pytest.mark.asyncio
async def test_invalid_coverage_still_returns_source_linked_partial_report():
    agent, evaluator, _ = components(
        [[article(1), article(2)]],
        [claim_batch(candidate(1), candidate(2)), "invalid", '{"query":""}'],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert result.report.coverage == "partial"
    assert len(result.report.findings) == 2
    assert "Reliable assessment" in result.report.markdown


def test_report_endpoint(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(
        return_value=[article(1), article(2)]
    ))
    monkeypatch.setattr(OllamaClient, "complete", AsyncMock(
        side_effect=[claim_batch(candidate(1), candidate(2)), coverage([1, 2])]
    ))
    response = TestClient(app).post("/v1/agent/report", json={"query": "Research AI chips"})
    assert response.status_code == 200
    body = response.json()
    assert body["report"]["coverage"] == "sufficient"
    assert body["report"]["citations"][0]["url"] == "https://publisher-1.com/report/1"
    assert body["performance"]["total_ms"] >= 0
    assert {"search", "article_retrieval", "evaluation_including_claims", "claim_extraction", "report_composition"} <= set(body["performance"]["stages_ms"])


def test_quick_mode_stops_after_one_round(monkeypatch):
    search = AsyncMock(return_value=[article(1), article(2)])
    complete = AsyncMock(side_effect=[claim_batch(candidate(1), candidate(2)), coverage([1, 2], False, "new query")])
    monkeypatch.setattr(WebSearchService, "search_many", search)
    monkeypatch.setattr(OllamaClient, "complete", complete)
    body = TestClient(app).post("/v1/agent/report", json={"query": "Research AI chips", "mode": "quick"}).json()
    assert body["mode"] == "quick"
    assert body["status"] == "round_limit"
    assert body["report"]["coverage"] == "partial"
    assert len(body["rounds"]) == search.await_count == 1
    assert complete.await_count == 2
    assert "Quick research" in body["report"]["markdown"]


def test_invalid_mode_rejected():
    assert TestClient(app).post("/v1/agent/report", json={"query": "Research AI chips", "mode": "turbo"}).status_code == 422


def test_stream_returns_real_events_and_report(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(return_value=[article(1), article(2)]))
    monkeypatch.setattr(OllamaClient, "complete", AsyncMock(side_effect=[claim_batch(candidate(1), candidate(2)), coverage([1, 2])]))
    response = TestClient(app).post("/v1/agent/report/stream", json={"query": "Research AI chips", "mode": "quick"})
    assert response.status_code == 200
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[0]["stage"] == "planning"
    assert {"search", "articles", "claims", "coverage", "report"} <= {e.get("stage") for e in events}
    assert events[-1]["type"] == "result"
    assert events[-1]["report"]["report"]["coverage"] == "sufficient"
    assert events[-1]["report"]["mode"] == "quick"


def test_stream_handles_no_sources(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(return_value=[]))
    response = TestClient(app).post("/v1/agent/report/stream", json={"query": "Research AI chips"})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[-1]["type"] == "error"
    assert "No public sources" in events[-1]["message"]


@pytest.mark.asyncio
async def test_invalid_entry_does_not_discard_valid_claims():
    agent, evaluator, _ = components(
        [[article(1), article(2), article(3)]],
        [claim_batch(candidate(1), {"source_id": 2, "span_id": "nonsense"}, candidate(3)), coverage([1, 2])],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert [c.source_id for c in result.claims] == [1, 3]
    assert result.rejected_claims == 1
    assert result.omitted_sources == 1
    assert result.claim_extraction_failures == 0


@pytest.mark.asyncio
async def test_duplicate_excerpts_do_not_create_second_claim():
    first = article(1)
    duplicate = article(2).model_copy(update={"article_excerpt": first.article_excerpt})
    agent, evaluator, llm = components(
        [[first, duplicate, article(3)]],
        [claim_batch(candidate(1), candidate(3)), coverage([1, 2])],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert len(result.sources) == 3
    assert result.sources_examined == 2
    assert [claim.source_id for claim in result.claims] == [1, 3]
    assert llm.complete.await_count == 2
    assert '"source_id": 2' not in llm.complete.await_args_list[0].args[0]
    assert "duplicate article inputs" in result.report.markdown


@pytest.mark.asyncio
@pytest.mark.parametrize("summary,expected", [
    ("Chip competitors are expanding their accelerator offerings [1, 2]", [1, 2]),
    ("Chip competitors are expanding their accelerator offerings [1, 99]", None),
    ("Chip competitors are expanding their accelerator offerings", None),
    ("The summary is provided to give context [1]", None),
    ("Chip competitors are expanding their accelerator offerings [3]", None),
])
async def test_synthesis_reuses_coverage_call_and_checks_references(summary, expected):
    reply = json.loads(coverage([1, 2]))
    reply["summary"] = summary
    agent, evaluator, llm = components(
        [[article(1), article(2), article(3)]],
        [claim_batch(candidate(1), candidate(2), candidate(3)), json.dumps(reply)],
    )
    result = build_report(await agent.run("Research AI chips"), evaluator)
    assert llm.complete.await_count == 2
    if expected:
        assert result.report.synthesis.claim_ids == expected
        assert result.report.synthesis.text == summary.rsplit(" [", 1)[0]
        assert "## Research summary" in result.report.markdown
        assert "[2](<https://publisher-2.com/report/2>)" in result.report.markdown
    else:
        assert result.report.synthesis is None
        assert "## Research summary" not in result.report.markdown
        assert result.report.overview_claim_ids


def test_stream_includes_summary_without_extra_model_call(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(return_value=[article(1), article(2)]))
    review = json.loads(coverage([1, 2]))
    review["summary"] = "Two manufacturers introduced custom AI accelerators [1, 2]"
    complete = AsyncMock(side_effect=[claim_batch(candidate(1), candidate(2)), json.dumps(review)])
    monkeypatch.setattr(OllamaClient, "complete", complete)
    response = TestClient(app).post("/v1/agent/report/stream", json={"query": "Who is building AI accelerators?", "mode": "quick"})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[-1]["type"] == "result"
    assert events[-1]["report"]["report"]["synthesis"] == {
        "text": "Two manufacturers introduced custom AI accelerators",
        "claim_ids": [1, 2],
    }
    assert complete.await_count == 2
