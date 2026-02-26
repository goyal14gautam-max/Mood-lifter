from __future__ import annotations

from typing import Any


class PlaylistCuratorAgent:
    async def curate(self, songs: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
        return None


playlist_curator_agent = PlaylistCuratorAgent()
