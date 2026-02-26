import hashlib
from typing import Any

from app.agents.emotion_parser_agent import emotion_parser_agent
from app.services.cache import cache_service
from app.utils.vad import clamp

EMOTIONS = [
    'joy', 'sadness', 'anger', 'fear', 'surprise', 'disgust', 'anxiety', 'stress',
    'fatigue', 'excitement', 'calm', 'energized', 'focused', 'overwhelmed', 'peaceful', 'motivated'
]


class EmotionService:
    @staticmethod
    def _hash_text(text: str) -> str:
        return hashlib.sha1(text.strip().lower().encode('utf-8')).hexdigest()

    async def parse_mood_text(self, mood_text: str) -> dict[str, Any]:
        cache_key = f'emotion:parse:{self._hash_text(mood_text)}'
        cached = await cache_service.get_json(cache_key)
        if cached:
            return cached

        agent_result = await emotion_parser_agent.parse(mood_text)
        if agent_result and 'current_state' in agent_result and 'target_state' in agent_result:
            await cache_service.set_json(cache_key, agent_result, 7 * 24 * 3600)
            return agent_result

        lower = mood_text.lower()
        current = {
            'valence': -0.2,
            'arousal': 0.4,
            'dominance': 0.4,
            'emotions': ['stress'],
            'intensity': 0.6,
        }
        target = {
            'valence': 0.4,
            'arousal': 0.5,
            'dominance': 0.6,
            'emotions': ['calm', 'focused'],
            'intensity': 0.7,
        }

        if 'overwhelmed' in lower or 'exhausted' in lower or 'tired' in lower:
            current.update({'valence': -0.5, 'arousal': 0.25, 'dominance': 0.25, 'emotions': ['stress', 'fatigue']})
        if 'anxious' in lower:
            current.update({'valence': -0.6, 'arousal': 0.75, 'dominance': 0.2, 'emotions': ['anxiety']})
        if 'calm' in lower:
            target['emotions'] = ['calm']
            target['arousal'] = 0.3
            target['valence'] = 0.45
        if 'energized' in lower or 'energy' in lower:
            target['emotions'] = list(set(target['emotions'] + ['energized']))
            target['arousal'] = 0.65
            target['valence'] = 0.55
        if 'focused' in lower:
            target['emotions'] = list(set(target['emotions'] + ['focused']))
            target['dominance'] = 0.75

        current['valence'] = clamp(current['valence'], -1, 1)
        current['arousal'] = clamp(current['arousal'], 0, 1)
        current['dominance'] = clamp(current['dominance'], 0, 1)
        current['intensity'] = clamp(current['intensity'], 0, 1)
        target['valence'] = clamp(target['valence'], -1, 1)
        target['arousal'] = clamp(target['arousal'], 0, 1)
        target['dominance'] = clamp(target['dominance'], 0, 1)
        target['intensity'] = clamp(target['intensity'], 0, 1)

        out = {'current_state': current, 'target_state': target}
        await cache_service.set_json(cache_key, out, 7 * 24 * 3600)
        return out


emotion_service = EmotionService()
