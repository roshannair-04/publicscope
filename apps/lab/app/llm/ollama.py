import httpx
from time import perf_counter

from app.agent.profiling import record_model_call


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def complete(self, prompt: str, *, schema: dict | None = None) -> str:
        payload = {"model": self.model, "prompt": prompt, "stream": False}
        if schema is not None:
            payload["format"] = schema
            payload["options"] = {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 600,
            }
        start = perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            record_model_call(perf_counter() - start, data)
            return data["response"].strip()

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.is_success
        except httpx.HTTPError:
            return False
