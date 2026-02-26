from __future__ import annotations

import json
from typing import Any

from app.core.config import get_settings

settings = get_settings()

PROMPT = """
You design emotional music journeys. Return strict JSON:
{
  "phases": [
    {
      "name": "...",
      "description": "...",
      "emotion_target": {"valence": -1..1, "arousal": 0..1, "dominance": 0..1},
      "duration_minutes": int,
      "color": "#RRGGBB"
    }
  ],
  "reasoning": "..."
}
Keep 3-5 phases with smooth progression.
"""


class JourneyPlannerAgent:
    async def plan(self, current_state: dict[str, Any], target_state: dict[str, Any]) -> dict[str, Any] | None:
        if not settings.openai_api_key:
            return None
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)
            response = await client.responses.create(
                model=settings.openai_model,
                input=[
                    {"role": "system", "content": PROMPT},
                    {
                        "role": "user",
                        "content": json.dumps({"current_state": current_state, "target_state": target_state}),
                    },
                ],
                response_format={"type": "json_object"},
            )
            data = json.loads(response.output_text)
            if not isinstance(data.get("phases"), list):
                return None
            return data
        except Exception:
            return None


journey_planner_agent = JourneyPlannerAgent()

