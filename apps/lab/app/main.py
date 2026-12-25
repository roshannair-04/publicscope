import asyncio
import json
import logging
import sqlite3
from uuid import UUID
from contextlib import suppress

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from app.agent.evaluator import AssessmentError, EvidenceEvaluator
from app.agent.claims import ClaimEvidenceEvaluator
from app.agent.orchestrator import NoSourcesError, ResearchAgent
from app.agent.report import build_report
from app.agent.profiling import ResearchProfiler, active_profiler, measure
from app.agent.progress import emit, progress_sink

from app.agent.planner import ResearchPlanner
from app.config import Settings, get_settings
from app.llm.ollama import OllamaClient
from app.schemas import (
    AgentReportResponse, AgentResearchResponse, HealthResponse, LLMHealthResponse,
    ReportRequest, ResearchRequest, ResearchResponse,
)
from app.services.search import WebSearchService
from app.services.articles import ArticleService
from app.services.storage import ResearchStore

app = FastAPI(
    title="PublicScope Lab API",
    version="0.1.0",
    description="Local-first research-agent laboratory for PublicScope.",
)


@app.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(status="ok", service=settings.app_name)


@app.get("/health/llm", response_model=LLMHealthResponse)
async def llm_health(settings: Settings = Depends(get_settings)) -> LLMHealthResponse:
    client = OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout=settings.request_timeout_seconds,
    )
    available = await client.is_available()
    return LLMHealthResponse(
        status="available" if available else "unavailable",
        provider="ollama",
        model=settings.ollama_model,
    )


@app.post("/v1/research", response_model=ResearchResponse)
async def research(
    request: ResearchRequest,
    settings: Settings = Depends(get_settings),
) -> ResearchResponse:
    plan = ResearchPlanner().create_plan(request.query)
    search = WebSearchService(results_per_query=settings.search_results)

    try:
        sources = await search.search_many(plan.search_queries)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="The public web search provider could not complete the request.",
        ) from exc

    if not sources:
        raise HTTPException(
            status_code=503,
            detail=(
                "No public sources were returned. Check the internet connection "
                "or try the request again."
            ),
        )

    return ResearchResponse(
        query=request.query,
        status="sources_retrieved",
        plan=plan,
        sources=sources,
    )


@app.post("/v1/agent/research", response_model=AgentResearchResponse)
async def agent_research(
    request: ResearchRequest,
    settings: Settings = Depends(get_settings),
) -> AgentResearchResponse:
    llm = OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout=max(180.0, settings.request_timeout_seconds),
    )
    agent = ResearchAgent(
        WebSearchService(results_per_query=settings.search_results),
        EvidenceEvaluator(llm),
    )
    try:
        return await agent.run(request.query)
    except NoSourcesError as exc:
        raise HTTPException(status_code=503, detail="No public sources were returned.") from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="A provider timed out.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="A provider was unavailable.") from exc
    except AssessmentError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/v1/agent/report", response_model=AgentReportResponse)
async def agent_report(
    request: ReportRequest,
    settings: Settings = Depends(get_settings),
) -> AgentReportResponse:
    llm = OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout=max(180.0, settings.request_timeout_seconds),
    )
    evaluator = ClaimEvidenceEvaluator(llm)
    quick = request.mode == "quick"
    store = ResearchStore(settings.database_path)
    articles = ArticleService(max_per_round=4 if quick else None, store=store,
                              cache_ttl_seconds=settings.article_cache_ttl_seconds)
    agent = ResearchAgent(
        WebSearchService(results_per_query=min(settings.search_results, 4) if quick else settings.search_results),
        evaluator, articles=articles,
        max_rounds=1 if quick else None, max_sources=8 if quick else None,
    )
    profiler = ResearchProfiler()
    token = active_profiler.set(profiler)
    try:
        research = await agent.run(request.query)
        emit("report", "Composing the cited research report")
        with measure("report_composition"):
            result = build_report(research, evaluator, mode=request.mode)
        result.performance = profiler.snapshot()
        result.article_cache_hits = articles.cache_hits
        emit("storage", "Saving investigation locally")
        try:
            result = await asyncio.to_thread(store.save_report, result)
        except (sqlite3.Error, OSError):
            logging.getLogger(__name__).exception("Could not save investigation")
        return result
    except NoSourcesError as exc:
        raise HTTPException(status_code=503, detail="No public sources were returned.") from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="A provider timed out.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="A provider was unavailable.") from exc
    except AssessmentError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally:
        active_profiler.reset(token)


@app.get("/v1/investigations")
async def list_investigations(settings: Settings = Depends(get_settings)):
    try:
        return await asyncio.to_thread(ResearchStore(settings.database_path).list_reports)
    except (sqlite3.Error, OSError) as exc:
        raise HTTPException(status_code=503, detail="Local history is unavailable.") from exc


@app.get("/v1/investigations/{investigation_id}", response_model=AgentReportResponse)
async def get_investigation(investigation_id: UUID, settings: Settings = Depends(get_settings)):
    try:
        result = await asyncio.to_thread(ResearchStore(settings.database_path).get_report, str(investigation_id))
    except (sqlite3.Error, OSError) as exc:
        raise HTTPException(status_code=503, detail="Local history is unavailable.") from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return result


@app.post("/v1/agent/report/stream")
async def agent_report_stream(request: ReportRequest, settings: Settings = Depends(get_settings)):
    """Stream newline-delimited JSON; the final event contains the unchanged report schema."""
    async def events():
        queue: asyncio.Queue[dict] = asyncio.Queue()

        async def run():
            token = progress_sink.set(queue.put_nowait)
            try:
                result = await agent_report(request, settings)
                queue.put_nowait({"type": "result", "report": result.model_dump(mode="json")})
            except HTTPException as exc:
                queue.put_nowait({"type": "error", "message": str(exc.detail)})
            except Exception:
                logging.getLogger(__name__).exception("Streaming research failed")
                queue.put_nowait({"type": "error", "message": "Research could not be completed."})
            finally:
                progress_sink.reset(token)

        task = asyncio.create_task(run())
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=10)
                except asyncio.TimeoutError:
                    event = {"type": "heartbeat"}
                yield json.dumps(event, ensure_ascii=False) + "\n"
                if event["type"] in {"result", "error"}:
                    break
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={
        "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no",
    })
