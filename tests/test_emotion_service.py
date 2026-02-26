import pytest

from app.services.emotion_service import emotion_service


@pytest.mark.asyncio
async def test_emotion_parse_has_required_keys() -> None:
    out = await emotion_service.parse_mood_text('I feel exhausted and overwhelmed, I want to be calm and focused')
    assert 'current_state' in out
    assert 'target_state' in out
    assert -1 <= out['current_state']['valence'] <= 1
    assert 0 <= out['target_state']['arousal'] <= 1
