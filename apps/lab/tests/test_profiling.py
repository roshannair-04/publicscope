import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest

from app.agent.profiling import ResearchProfiler, active_profiler, measure
from app.llm.ollama import OllamaClient


@pytest.mark.asyncio
async def test_profiles_are_request_local():
    async def run(key):
        profile = ResearchProfiler()
        token = active_profiler.set(profile)
        try:
            with measure(key):
                await asyncio.sleep(0)
            return profile.snapshot()
        finally:
            active_profiler.reset(token)

    first, second = await asyncio.gather(run("first"), run("second"))
    assert set(first.stages_ms) == {"first"}
    assert set(second.stages_ms) == {"second"}
    assert first.total_ms >= first.stages_ms["first"]
    assert active_profiler.get() is None


@pytest.mark.asyncio
async def test_ollama_metrics_are_collected_without_altering_completion(monkeypatch):
    profile = ResearchProfiler()
    token = active_profiler.set(profile)
    response = httpx.Response(200, request=httpx.Request("POST", "http://localhost/api/generate"), json={
        "response": "hello", "load_duration": 2_000_000,
        "prompt_eval_duration": 10_000_000, "eval_duration": 20_000_000,
        "prompt_eval_count": 15, "eval_count": 8,
    })
    monkeypatch.setattr(httpx.AsyncClient, "post", AsyncMock(return_value=response))
    try:
        assert await OllamaClient("http://localhost", "test").complete("prompt") == "hello"
        timing, = profile.model_calls
        assert timing.load_ms == 2
        assert timing.prompt_eval_ms == 10
        assert timing.generation_ms == 20
        assert timing.prompt_tokens == 15
        assert timing.generated_tokens == 8
    finally:
        active_profiler.reset(token)
