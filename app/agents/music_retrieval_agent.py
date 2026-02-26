from __future__ import annotations

from typing import Any


class MusicRetrievalAgent:
    async def search(self, phase_target: dict[str, Any]) -> list[str] | None:
        return None


music_retrieval_agent = MusicRetrievalAgent()
