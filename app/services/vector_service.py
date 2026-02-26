from __future__ import annotations

from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qm

from app.core.config import get_settings

settings = get_settings()


class VectorService:
    def __init__(self) -> None:
        self._client: AsyncQdrantClient | None = None

    async def client(self) -> AsyncQdrantClient:
        if self._client is None:
            if settings.qdrant_url.startswith('local://'):
                path = settings.qdrant_url.replace('local://', '', 1)
                self._client = AsyncQdrantClient(path=path)
            else:
                self._client = AsyncQdrantClient(url=settings.qdrant_url, timeout=10.0)
        return self._client

    @staticmethod
    def phase_to_vector(phase_target: dict[str, Any]) -> list[float]:
        return [
            float(phase_target.get('valence', 0.0)),
            float(phase_target.get('arousal', 0.5)),
            float(phase_target.get('dominance', 0.5)),
            float(phase_target.get('arousal', 0.5)),
            0.5,
            min(max(float(phase_target.get('arousal', 0.5)) * 0.8, 0.0), 1.0),
        ]

    async def search_song_ids(self, phase_target: dict[str, Any], limit: int) -> list[str]:
        client = await self.client()
        query_vector = self.phase_to_vector(phase_target)
        points = await client.query_points(
            collection_name=settings.qdrant_collection,
            query=query_vector,
            limit=max(limit, 1),
            with_payload=True,
        )
        out: list[str] = []
        for p in points.points:
            if isinstance(p.id, str):
                out.append(p.id)
        return out

    async def ensure_collection(self) -> None:
        client = await self.client()
        exists = await client.collection_exists(settings.qdrant_collection)
        if not exists:
            await client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=qm.VectorParams(size=6, distance=qm.Distance.COSINE),
            )


vector_service = VectorService()
