from __future__ import annotations

import json
from typing import Any

from app.core.config import get_settings
from app.utils.vad import clamp

settings = get_settings()

PROMPT = """
You are an expert emotion analyst. Parse the user's text and extract current and target emotional states.
Return strict JSON only, with structure:
{
  "current_state": {
    "valence": -1..1,
    "arousal": 0..1,
    "dominance": 0..1,
    "emotions": ["..."],
    "intensity": 0..1
  },
  "target_state": {
    "valence": -1..1,
    "arousal": 0..1,
    "dominance": 0..1,
    "emotions": ["..."],
    "intensity": 0..1
  }
}
"""


class EmotionParserAgent:
    async def parse(self, mood_text: str) -> dict[str, Any] | None:
        payload = await self._try_openai(mood_text)
        if payload:
            return payload

        payload = await self._try_anthropic(mood_text)
        return payload

    async def _try_openai(self, mood_text: str) -> dict[str, Any] | None:
        if not settings.openai_api_key:
            return None
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)
            response = await client.responses.create(
                model=settings.openai_model,
                input=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": mood_text},
                ],
                response_format={"type": "json_object"},
            )
            text = response.output_text
            data = json.loads(text)
            return self._validate(data)
        except Exception:
            return None

    async def _try_anthropic(self, mood_text: str) -> dict[str, Any] | None:
        if not settings.anthropic_api_key:
            return None
        try:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=settings.anthropic_api_key, timeout=settings.llm_timeout_seconds)
            msg = await client.messages.create(
                model=settings.anthropic_model,
                max_tokens=500,
                temperature=0,
                system=PROMPT,
                messages=[{"role": "user", "content": mood_text}],
            )
            text = ""
            for c in msg.content:
                if getattr(c, "type", "") == "text":
                    text += c.text
            data = json.loads(text.strip())
            return self._validate(data)
        except Exception:
            return None

    def _validate(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        try:
            out = {
                "current_state": self._state(payload["current_state"]),
                "target_state": self._state(payload["target_state"]),
            }
            return out
        except Exception:
            return None

    @staticmethod
    def _state(value: dict[str, Any]) -> dict[str, Any]:
        emotions = value.get("emotions", [])
        if not isinstance(emotions, list):
            emotions = []
        emotions = [str(x).lower() for x in emotions[:4] if str(x).strip()]
        if not emotions:
            emotions = ["neutral"]

        return {
            "valence": clamp(float(value.get("valence", 0.0)), -1.0, 1.0),
            "arousal": clamp(float(value.get("arousal", 0.5)), 0.0, 1.0),
            "dominance": clamp(float(value.get("dominance", 0.5)), 0.0, 1.0),
            "emotions": emotions,
            "intensity": clamp(float(value.get("intensity", 0.5)), 0.0, 1.0),
        }


emotion_parser_agent = EmotionParserAgent()

