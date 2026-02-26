from app.utils.vad import calculate_emotional_distance


def test_emotional_distance_zero_for_equal_states() -> None:
    state = {'valence': 0.1, 'arousal': 0.3, 'dominance': 0.5}
    assert calculate_emotional_distance(state, state) == 0.0


def test_emotional_distance_positive() -> None:
    a = {'valence': -0.5, 'arousal': 0.2, 'dominance': 0.2}
    b = {'valence': 0.5, 'arousal': 0.7, 'dominance': 0.8}
    assert calculate_emotional_distance(a, b) > 0
