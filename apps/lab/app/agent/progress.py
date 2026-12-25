"""Request-scoped events, emitted only when a real pipeline step runs."""
from contextvars import ContextVar
from collections.abc import Callable

progress_sink: ContextVar[Callable[[dict], None] | None] = ContextVar("progress_sink", default=None)


def emit(stage: str, message: str, **details) -> None:
    sink = progress_sink.get()
    if sink is not None:
        sink({"type": "progress", "stage": stage, "message": message, **details})
