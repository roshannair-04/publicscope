import json
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.agent.evaluator import AssessmentError, EvidenceEvaluator
from app.agent.orchestrator import NoSourcesError, ResearchAgent
from app.llm.ollama import OllamaClient
from app.main import app
from app.schemas import Source
from app.services.search import WebSearchService


def source(number):
    return Source(
        title=f"Source {number}",
        url=f"https://example.com/{number}",
        snippet="Sample evidence for testing the research loop.",
        search_query="test query",
        article_url=f"https://publisher-{number}.com/report",
        article_excerpt="Substantive sample evidence. " * 20,
        content_status="extracted",
    )


def decision(sufficient=False, follow_up="more specific evidence", ids=(1,)):
    return json.dumps({
        "sufficient": sufficient,
        "summary": "Test assessment.",
        "gaps": [] if sufficient else ["Missing detail"],
        "relevant_source_ids": list(ids),
        "follow_up_query": follow_up,
    })


def make_agent(search_batches, decisions):
    search = WebSearchService()
    search.search_many = AsyncMock(side_effect=search_batches)
    llm = OllamaClient("http://localhost:11434", "test-model")
    llm.complete = AsyncMock(side_effect=decisions)
    return ResearchAgent(search, EvidenceEvaluator(llm)), search, llm


@pytest.mark.asyncio
async def test_agent_searches_again_then_stops():
    agent, search, llm = make_agent(
        [[source(1)], [source(1), source(2)]],
        [decision(), decision(True, "", (1, 2))],
    )
    response = await agent.run("How is Nvidia being challenged?")
    assert response.status == "sufficient"
    assert len(response.rounds) == 2
    assert response.rounds[1].search_queries == ["more specific evidence"]
    assert response.rounds[1].new_sources == 1
    assert len(response.sources) == 2
    assert search.search_many.await_count == llm.complete.await_count == 2


@pytest.mark.asyncio
async def test_agent_stops_at_three_rounds():
    agent, _, llm = make_agent(
        [[source(1)], [source(2)], [source(3)]],
        [decision(follow_up="second search"), decision(follow_up="third search"),
         decision(follow_up="fourth search")],
    )
    response = await agent.run("Research AI chips")
    assert response.status == "round_limit"
    assert llm.complete.await_count == 3
    assert response.rounds[-1].assessment.sufficient is False


@pytest.mark.asyncio
async def test_agent_never_repeats_query():
    agent, search, _ = make_agent(
        [[source(1)]], [decision(follow_up="  RESEARCH AI CHIPS?"), '{"query":"Research AI chips"}']
    )
    response = await agent.run("Research AI chips")
    assert response.status == "no_novel_query"
    assert search.search_many.await_count == 1


@pytest.mark.asyncio
async def test_agent_stops_when_search_adds_nothing():
    agent, _, llm = make_agent(
        [[source(1)], [source(1)]], [decision()]
    )
    response = await agent.run("Research AI chips")
    assert response.status == "no_new_sources"
    assert response.rounds[-1].assessment is None
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_agent_rejects_nonexistent_citation():
    agent, _, _ = make_agent([[source(1)]], [decision(ids=(42,))])
    with pytest.raises(AssessmentError, match="unknown source"):
        await agent.run("Research AI chips")


@pytest.mark.asyncio
async def test_agent_rejects_invalid_model_output():
    agent, _, _ = make_agent([[source(1)]], ["not JSON"])
    with pytest.raises(AssessmentError, match="invalid evidence"):
        await agent.run("Research AI chips")


@pytest.mark.asyncio
async def test_agent_cannot_claim_sufficiency_from_only_one_source():
    agent, _, _ = make_agent(
        [[source(1)]], [decision(True, "", (1,)), '{"query":""}']
    )
    response = await agent.run("Research AI chips")
    assert response.status == "no_novel_query"
    assert response.rounds[0].assessment.sufficient is False


@pytest.mark.asyncio
async def test_agent_requires_initial_sources():
    agent, _, llm = make_agent([[]], [])
    with pytest.raises(NoSourcesError):
        await agent.run("Research AI chips")
    llm.complete.assert_not_awaited()


def test_agent_endpoint(monkeypatch):
    monkeypatch.setattr(WebSearchService, "search_many", AsyncMock(
        return_value=[source(1), source(2)]
    ))
    monkeypatch.setattr(OllamaClient, "complete", AsyncMock(
        return_value=decision(True, "", (1, 2))
    ))
    response = TestClient(app).post(
        "/v1/agent/research", json={"query": "Research AI chips"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "sufficient"


@pytest.mark.asyncio
async def test_repeated_query_gets_one_revision():
    agent, search, _ = make_agent(
        [[source(1)], [source(2)]],
        [decision(follow_up="Research AI chips"),
         '{"query":"AI accelerator manufacturer annual reports"}',
         decision(True, "", (1, 2))],
    )
    response = await agent.run("Research AI chips")
    assert response.status == "sufficient"
    assert response.rounds[0].revised_query == "AI accelerator manufacturer annual reports"
    assert response.rounds[1].search_queries == [response.rounds[0].revised_query]
    assert search.search_many.await_count == 2


@pytest.mark.asyncio
async def test_headlines_cannot_establish_sufficiency():
    headlines = [source(i).model_copy(update={
        "article_url": None, "article_excerpt": "", "content_status": "unavailable",
    }) for i in (1, 2)]
    agent, _, _ = make_agent(
        [headlines], [decision(True, "", (1, 2)), '{"query":""}']
    )
    response = await agent.run("Research AI chips")
    assert response.status == "no_novel_query"
    assert response.rounds[0].extracted_articles == 0
    assert not response.rounds[0].assessment.sufficient


@pytest.mark.asyncio
async def test_subdomains_do_not_count_as_separate_publishers():
    articles = [
        source(1).model_copy(update={"article_url": "https://a.example.com/report"}),
        source(2).model_copy(update={"article_url": "https://b.example.com/report"}),
    ]
    agent, _, llm = make_agent(
        [articles], [decision(True, "", (1, 2)), '{"query":""}']
    )
    response = await agent.run("Research AI chips")
    assert response.status == "no_novel_query"
    assert "Substantive sample evidence" in llm.complete.await_args_list[0].args[0]


def test_context_preserves_evidence_from_initial_and_follow_up_queries():
    articles = [
        source(i).model_copy(update={
            "search_query": "original research" if i <= 6 else (
                "first follow up" if i <= 12 else "second follow up"
            ),
        })
        for i in range(1, 18)
    ]
    selected = EvidenceEvaluator.select_sources("Research AI chips", articles)
    ids = {i for i, _ in selected}
    queries = {s.search_query for _, s in selected}
    assert queries == {"original research", "first follow up", "second follow up"}
    assert len(ids) == 8
    assert any(i <= 6 for i in ids)
    assert any(i > 12 for i in ids)


def test_context_prioritizes_relevant_article_within_query():
    articles = [source(i) for i in range(1, 10)]
    articles[-1] = articles[-1].model_copy(update={
        "title": "Nvidia AI chip competition",
        "article_excerpt": "Nvidia AI chips face competition from custom accelerators.",
    })
    selected = EvidenceEvaluator.select_sources("Nvidia AI chip competition", articles)
    assert selected[0][0] == 9
