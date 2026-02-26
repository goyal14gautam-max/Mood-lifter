from math import sqrt


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def calculate_emotional_distance(state1: dict, state2: dict) -> float:
    return sqrt(
        (float(state1['valence']) - float(state2['valence'])) ** 2
        + (float(state1['arousal']) - float(state2['arousal'])) ** 2
        + (float(state1.get('dominance', 0.5)) - float(state2.get('dominance', 0.5))) ** 2
    )
