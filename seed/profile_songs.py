#!/usr/bin/env python3
"""
Profile raw songs into emotional/audio features and embedding-ready text.

Input:
  - seed/out/songs_raw.json

Output:
  - seed/out/songs_profiled.json
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any


POSITIVE_HINTS = {
    "happy",
    "joy",
    "uplifting",
    "inspire",
    "hope",
    "love",
    "sun",
    "light",
    "dance",
}
NEGATIVE_HINTS = {
    "sad",
    "dark",
    "lonely",
    "pain",
    "grief",
    "anxious",
    "stress",
    "melancholy",
}
CALM_HINTS = {"ambient", "chill", "meditation", "sleep", "drone", "calm", "peaceful"}
ENERGETIC_HINTS = {"rock", "metal", "edm", "electronic", "punk", "drum", "fast", "energetic"}


@dataclass
class Profile:
    valence: float
    arousal: float
    dominance: float
    energy: float
    tempo: int
    danceability: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "valence": round(self.valence, 4),
            "arousal": round(self.arousal, 4),
            "dominance": round(self.dominance, 4),
            "energy": round(self.energy, 4),
            "tempo": int(self.tempo),
            "danceability": round(self.danceability, 4),
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="seed/out/songs_raw.json")
    parser.add_argument("--output", default="seed/out/songs_profiled.json")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _collect_tokens(song: dict[str, Any]) -> set[str]:
    fields = [
        song.get("title", ""),
        song.get("artist", ""),
        song.get("album", ""),
        song.get("genre", ""),
        " ".join(song.get("tags", []) if isinstance(song.get("tags"), list) else []),
    ]
    text = " ".join(str(v).lower() for v in fields)
    tokens = set()
    for t in text.replace("/", " ").replace("-", " ").replace("_", " ").split():
        token = t.strip(",.;:!?()[]{}\"'")
        if token:
            tokens.add(token)
    return tokens


def _score_hits(tokens: set[str], hints: set[str]) -> int:
    return len(tokens.intersection(hints))


def infer_profile(song: dict[str, Any], rng: random.Random) -> Profile:
    tokens = _collect_tokens(song)

    pos = _score_hits(tokens, POSITIVE_HINTS)
    neg = _score_hits(tokens, NEGATIVE_HINTS)
    calm = _score_hits(tokens, CALM_HINTS)
    energetic = _score_hits(tokens, ENERGETIC_HINTS)

    base_valence = 0.0 + 0.15 * pos - 0.15 * neg
    base_arousal = 0.45 + 0.12 * energetic - 0.1 * calm
    base_dominance = 0.5 + 0.08 * pos - 0.08 * neg + 0.05 * energetic

    duration = int(song.get("duration_seconds", 180) or 180)
    if duration > 420:
        base_arousal -= 0.05
    if duration < 140:
        base_arousal += 0.03

    valence = clamp(base_valence + rng.uniform(-0.12, 0.12), -1.0, 1.0)
    arousal = clamp(base_arousal + rng.uniform(-0.1, 0.1), 0.0, 1.0)
    dominance = clamp(base_dominance + rng.uniform(-0.1, 0.1), 0.0, 1.0)
    energy = clamp(0.3 + arousal * 0.6 + rng.uniform(-0.08, 0.08), 0.0, 1.0)
    danceability = clamp(0.35 + arousal * 0.5 + 0.1 * pos + rng.uniform(-0.12, 0.12), 0.0, 1.0)
    tempo = int(clamp(70 + arousal * 90 + energetic * 8 - calm * 5 + rng.randint(-8, 8), 55, 185))

    return Profile(
        valence=valence,
        arousal=arousal,
        dominance=dominance,
        energy=energy,
        tempo=tempo,
        danceability=danceability,
    )


def main() -> None:
    args = parse_args()
    rng = random.Random(args.seed)
    input_path = Path(args.input)
    output_path = Path(args.output)

    songs = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(songs, list):
        raise SystemExit("Input must be a JSON array")

    profiled = []
    for song in songs:
        profile = infer_profile(song, rng)
        item = dict(song)
        item["emotional_profile"] = {
            "valence": profile.valence,
            "arousal": profile.arousal,
            "dominance": profile.dominance,
        }
        item["audio_features"] = {
            "energy": profile.energy,
            "tempo": profile.tempo,
            "danceability": profile.danceability,
        }
        item["embedding_text"] = (
            f"Title: {song.get('title', '')}; Artist: {song.get('artist', '')}; "
            f"Genre: {song.get('genre', '')}; Tags: {', '.join(song.get('tags', []))}; "
            f"Valence: {profile.valence:.3f}; Arousal: {profile.arousal:.3f}; "
            f"Dominance: {profile.dominance:.3f}; Tempo: {profile.tempo}"
        )
        profiled.append(item)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(profiled, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Profiled {len(profiled)} songs -> {output_path}")


if __name__ == "__main__":
    main()
