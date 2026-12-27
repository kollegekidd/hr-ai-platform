import os
from typing import Any

import httpx

from app.core.config import get_settings


class AIEngineClient:
    def __init__(self) -> None:
        self.base_url = get_settings().ai_engine_url.rstrip("/")

    def _client(self, timeout: float = 180) -> httpx.AsyncClient:
        key = os.getenv("AI_ENGINE_API_KEY", "")
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        return httpx.AsyncClient(timeout=timeout, headers=headers, trust_env=False)

    async def document(self, filename: str, data: bytes, prompt: str, *, include_text=False) -> dict[str, Any]:
        async with self._client(920) as client:
            response = await client.post(
                f"{self.base_url}/v1/documents",
                files={"file": (filename, data)},
                data={"prompt": prompt, "include_text": str(include_text).lower()},
            )
            response.raise_for_status()
            return response.json()

    async def embeddings(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        prefix = "query: " if query else "passage: "
        async with self._client() as client:
            response = await client.post(
                f"{self.base_url}/v1/embeddings",
                json={"model": "multilingual-e5-small", "input": [prefix + t for t in texts]},
            )
            response.raise_for_status()
            return [item["embedding"] for item in response.json()["data"]]

    async def chat(self, messages: list[dict[str, str]], max_tokens: int = 256) -> dict[str, Any]:
        payload = {
            "model": get_settings().ai_model_name,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        async with self._client() as client:
            response = await client.post(f"{self.base_url}/v1/chat/completions", json=payload)
            response.raise_for_status()
            return response.json()
