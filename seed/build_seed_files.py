#!/usr/bin/env python3
"""
Convert profiled songs into DB seed files.

Input:
  - seed/out/songs_profiled.json

Outputs:
  - seed/out/songs_seed.sql
  - seed/out/songs_seed.ndjson
"""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="seed/out/songs_profiled.json")
    parser.add_argument("--sql-out", default="seed/out/songs_seed.sql")
    parser.add_argument("--ndjson-out", default="seed/out/songs_seed.ndjson")
    return parser.parse_args()


def q(s: str) -> str:
    return s.replace("'", "''")


def json_q(value: Any) -> str:
    return q(json.dumps(value, ensure_ascii=False))


def build_sql(rows: list[dict[str, Any]]) -> str:
    lines = [
        "-- Auto-generated seed SQL for MoodSong songs",
        "BEGIN;",
    ]
    for row in rows:
        song_id = str(uuid.uuid4())
        title = q(str(row.get("title", "Untitled")))
        artist = q(str(row.get("artist", "Unknown Artist")))
        album = q(str(row.get("album", "Unknown Album")))
        duration = int(row.get("duration_seconds", 180) or 180)
        spotify_uri = q(str(row.get("spotify_uri", "")))
        art = q(str(row.get("album_art_url", "")))
        audio_features = json_q(row.get("audio_features", {}))
        emotional = json_q(row.get("emotional_profile", {}))
        tags = row.get("tags", [])
        if not isinstance(tags, list):
            tags = []
        tags_sql = "ARRAY[" + ",".join(f"'{q(str(t))}'" for t in tags) + "]::text[]"

        lines.append(
            "INSERT INTO songs (id, title, artist, album, duration_seconds, spotify_uri, "
            "album_art_url, audio_features, emotional_profile, tags) "
            f"VALUES ('{song_id}', '{title}', '{artist}', '{album}', {duration}, "
            f"'{spotify_uri}', '{art}', '{audio_features}'::jsonb, '{emotional}'::jsonb, {tags_sql});"
        )
    lines.append("COMMIT;")
    return "\n".join(lines) + "\n"


def build_ndjson(rows: list[dict[str, Any]]) -> str:
    lines = []
    for row in rows:
        payload = {
            "id": str(uuid.uuid4()),
            "title": row.get("title", "Untitled"),
            "artist": row.get("artist", "Unknown Artist"),
            "album": row.get("album", "Unknown Album"),
            "duration_seconds": int(row.get("duration_seconds", 180) or 180),
            "track_url": row.get("track_url", ""),
            "album_art_url": row.get("album_art_url", ""),
            "audio_features": row.get("audio_features", {}),
            "emotional_profile": row.get("emotional_profile", {}),
            "tags": row.get("tags", []),
            "embedding_text": row.get("embedding_text", ""),
            "license": row.get("license", ""),
            "source_id": row.get("source_id", ""),
        }
        lines.append(json.dumps(payload, ensure_ascii=False))
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    songs = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(songs, list):
        raise SystemExit("Input must be a JSON array")

    sql_out = Path(args.sql_out)
    ndjson_out = Path(args.ndjson_out)
    sql_out.parent.mkdir(parents=True, exist_ok=True)

    sql_out.write_text(build_sql(songs), encoding="utf-8")
    ndjson_out.write_text(build_ndjson(songs), encoding="utf-8")

    print(f"Wrote SQL seed: {sql_out}")
    print(f"Wrote NDJSON seed: {ndjson_out}")


if __name__ == "__main__":
    main()
