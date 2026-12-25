"""Request-local wall-clock measurements; no prompts or article text are logged."""
from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter

from app.schemas import ModelTiming, ResearchPerformance


class ResearchProfiler:
    def __init__(self) -> None:
        self.started = perf_counter()
        self.stages: dict[str, float] = {}
        self.model_calls: list[ModelTiming] = []

    def snapshot(self) -> ResearchPerformance:
        return ResearchPerformance(
            total_ms=round((perf_counter() - self.started) * 1000, 2),
            stages_ms={key: round(value, 2) for key, value in self.stages.items()},
            model_calls=list(self.model_calls),
        )


active_profiler: ContextVar[ResearchProfiler | None] = ContextVar(
    "active_profiler", default=None
)


@contextmanager
def measure(stage: str):
    profile = active_profiler.get()
    if profile is None:
        yield
        return
    start = perf_counter()
    try:
        yield
    finally:
        profile.stages[stage] = profile.stages.get(stage, 0) + (perf_counter() - start) * 1000


def record_model_call(elapsed: float, response: dict) -> None:
    profile = active_profiler.get()
    if profile is None:
        return

    def number(key: str) -> int | None:
        value = response.get(key)
        return value if type(value) is int and value >= 0 else None

    def duration(key: str) -> float | None:
        value = number(key)
        return round(value / 1_000_000, 2) if value is not None else None

    profile.model_calls.append(ModelTiming(
        wall_ms=round(elapsed * 1000, 2), load_ms=duration("load_duration"),
        prompt_eval_ms=duration("prompt_eval_duration"), generation_ms=duration("eval_duration"),
        prompt_tokens=number("prompt_eval_count"), generated_tokens=number("eval_count"),
    ))
