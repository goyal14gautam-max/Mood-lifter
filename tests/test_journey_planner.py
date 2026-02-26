from app.services.journey_planner_service import journey_planner_service


def test_generate_phases_range_and_total_duration() -> None:
    current = {'valence': -0.5, 'arousal': 0.2, 'dominance': 0.3}
    target = {'valence': 0.6, 'arousal': 0.7, 'dominance': 0.8}

    result = journey_planner_service.generate_phases(current, target, 45)
    phases = result['phases']

    assert 3 <= len(phases) <= 5
    assert sum(x['duration_minutes'] for x in phases) == 45
    assert phases[0]['phase_number'] == 1
