"""Google Gemini embeddings for hybrid retrieval."""

from __future__ import annotations

import httpx

from core.config import get_settings


class GoogleEmbedder:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        dim: int | None = None,
        timeout_s: float = 30.0,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.google_api_key
        self.model = (model or settings.embedding_model).removeprefix("models/")
        self.dim = dim or settings.embedding_dim
        self.timeout_s = timeout_s

    async def embed(self, text: str) -> list[float]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:embedContent"
        payload = {
            "content": {"parts": [{"text": text[:8000] or " "}]},
            "outputDimensionality": self.dim,
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(
                url,
                params={"key": self.api_key},
                json=payload,
            )
            response.raise_for_status()
            values = response.json()["embedding"]["values"]
        return [float(v) for v in values]

    async def embed_many(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for text in texts:
            out.append(await self.embed(text))
        return out
