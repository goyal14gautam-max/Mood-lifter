#!/usr/bin/env python3
"""
Fetch a legal seed catalog from Internet Archive (public-domain / CC audio).

Outputs:
  - seed/out/songs_raw.json
  - seed/out/songs_raw.csv
  - optional downloaded previews in seed/out/audio/
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import requests
from slugify import slugify

IA_ADVANCED_SEARCH = "https://archive.org/advancedsearch.php"
IA_METADATA = "https://archive.org/metadata/{identifier}"
IA_DOWNLOAD = "https://archive.org/download/{identifier}/{filename}"
SEARCH_QUERIES = [
    'mediatype:(audio) AND collection:(opensource_audio)',
    'mediatype:(audio) AND collection:(etree)',
    'mediatype:(audio) AND (licenseurl:("creativecommons.org" OR "publicdomain"))',
]


@dataclass
class RawSong:
    source_id: str
    title: str
    artist: str
    album: str
    duration_seconds: int
    genre: str
    track_url: str
    album_art_url: str
    license: str
    year: str
    tags: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "title": self.title,
            "artist": self.artist,
            "album": self.album,
            "duration_seconds": self.duration_seconds,
            "genre": self.genre,
            "track_url": self.track_url,
            "album_art_url": self.album_art_url,
            "license": self.license,
            "year": self.year,
            "tags": self.tags,
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-count", type=int, default=500)
    parser.add_argument("--per-page", type=int, default=200)
    parser.add_argument("--max-pages", type=int, default=15)
    parser.add_argument("--download-audio", action="store_true")
    parser.add_argument("--max-downloads", type=int, default=100)
    parser.add_argument("--out-dir", default="seed/out")
    parser.add_argument("--sleep-ms", type=int, default=250)
    return parser.parse_args()


def _safe_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        return ", ".join(str(x) for x in value if x)
    return str(value).strip()


def _to_seconds(raw: Any) -> int:
    if raw is None:
        return 0
    if isinstance(raw, (int, float)):
        return int(raw)
    s = str(raw).strip()
    if not s:
        return 0
    if s.isdigit():
        return int(s)
    if ":" in s:
        parts = s.split(":")
        try:
            nums = [int(float(p)) for p in parts]
        except ValueError:
            return 0
        total = 0
        for n in nums:
            total = total * 60 + n
        return total
    try:
        return int(float(s))
    except ValueError:
        return 0


def _normalize_tags(*candidates: str) -> list[str]:
    tags: set[str] = set()
    for c in candidates:
        if not c:
            continue
        for token in re.split(r"[,;/|]", c.lower()):
            token = token.strip()
            if token:
                tags.add(token)
    return sorted(tags)


def search_documents(query: str, page: int, rows: int) -> list[dict[str, Any]]:
    fields = [
        "identifier",
        "title",
        "creator",
        "collection",
        "subject",
        "date",
        "licenseurl",
    ]
    params = {
        "q": query,
        "fl[]": fields,
        "rows": rows,
        "page": page,
        "output": "json",
        "sort[]": "downloads desc",
    }
    resp = requests.get(IA_ADVANCED_SEARCH, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data.get("response", {}).get("docs", [])


def fetch_metadata(identifier: str) -> dict[str, Any]:
    url = IA_METADATA.format(identifier=identifier)
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.json()


def pick_audio_files(metadata: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for f in metadata.get("files", []):
        name = _safe_str(f.get("name"))
        fmt = _safe_str(f.get("format")).lower()
        if not name:
            continue
        if name.lower().endswith((".mp3", ".ogg", ".flac", ".m4a")):
            yield f
            continue
        if "mp3" in fmt or "ogg" in fmt or "flac" in fmt or "m4a" in fmt:
            yield f


def song_from_file(
    doc: dict[str, Any],
    metadata: dict[str, Any],
    file_item: dict[str, Any],
) -> RawSong | None:
    identifier = _safe_str(doc.get("identifier"))
    if not identifier:
        return None

    title = _safe_str(file_item.get("title")) or _safe_str(file_item.get("name"))
    album_title = _safe_str(metadata.get("metadata", {}).get("title"))
    if not title:
        return None

    artist = (
        _safe_str(file_item.get("artist"))
        or _safe_str(metadata.get("metadata", {}).get("creator"))
        or _safe_str(doc.get("creator"))
        or "Unknown Artist"
    )
    genre = (
        _safe_str(file_item.get("genre"))
        or _safe_str(metadata.get("metadata", {}).get("subject"))
        or _safe_str(doc.get("subject"))
    )
    license_url = (
        _safe_str(file_item.get("licenseurl"))
        or _safe_str(metadata.get("metadata", {}).get("licenseurl"))
        or _safe_str(doc.get("licenseurl"))
        or "unknown"
    )
    year = _safe_str(file_item.get("year")) or _safe_str(doc.get("date"))

    duration_seconds = _to_seconds(file_item.get("length"))
    if duration_seconds <= 20:
        # Some IA files omit duration; keep with conservative default.
        duration_seconds = 180
    if duration_seconds >= 30 * 60:
        return None

    filename = _safe_str(file_item.get("name"))
    track_url = IA_DOWNLOAD.format(identifier=identifier, filename=filename)
    album_art_url = f"https://archive.org/services/img/{identifier}"

    tags = _normalize_tags(genre, _safe_str(metadata.get("metadata", {}).get("subject")))
    source_id = slugify(f"{identifier}-{filename}", max_length=96)

    return RawSong(
        source_id=source_id,
        title=title,
        artist=artist,
        album=album_title or "Unknown Album",
        duration_seconds=duration_seconds,
        genre=genre or "unknown",
        track_url=track_url,
        album_art_url=album_art_url,
        license=license_url,
        year=year,
        tags=tags,
    )


def write_outputs(items: list[RawSong], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "songs_raw.json"
    csv_path = out_dir / "songs_raw.csv"

    with json_path.open("w", encoding="utf-8") as f:
        json.dump([x.to_dict() for x in items], f, ensure_ascii=False, indent=2)

    fields = list(items[0].to_dict().keys()) if items else []
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for item in items:
            row = item.to_dict()
            row["tags"] = "|".join(item.tags)
            writer.writerow(row)


def maybe_download_audio(items: list[RawSong], out_dir: Path, max_downloads: int) -> int:
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    random.shuffle(items)
    downloaded = 0
    for item in items:
        if downloaded >= max_downloads:
            break
        ext = os.path.splitext(item.track_url)[1] or ".mp3"
        filename = f"{slugify(item.artist)}-{slugify(item.title)}-{item.source_id[:8]}{ext}"
        path = audio_dir / filename
        if path.exists():
            continue
        try:
            r = requests.get(item.track_url, timeout=60, stream=True)
            r.raise_for_status()
            with path.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 128):
                    if chunk:
                        f.write(chunk)
            downloaded += 1
        except requests.RequestException:
            continue
    return downloaded


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    songs: dict[str, RawSong] = {}

    for query in SEARCH_QUERIES:
        for page in range(1, args.max_pages + 1):
            docs = search_documents(query=query, page=page, rows=args.per_page)
            if not docs:
                break

            for doc in docs:
                identifier = _safe_str(doc.get("identifier"))
                if not identifier:
                    continue
                try:
                    metadata = fetch_metadata(identifier)
                except requests.RequestException:
                    continue

                for file_item in pick_audio_files(metadata):
                    song = song_from_file(doc=doc, metadata=metadata, file_item=file_item)
                    if not song:
                        continue
                    songs[song.source_id] = song
                    if len(songs) >= args.target_count:
                        break
                if len(songs) >= args.target_count:
                    break
            if len(songs) >= args.target_count:
                break
            time.sleep(args.sleep_ms / 1000)
        if len(songs) >= args.target_count:
            break

    result = list(songs.values())
    if not result:
        raise SystemExit("No songs fetched. Try increasing --max-pages.")

    write_outputs(result, out_dir)
    if args.download_audio:
        downloaded = maybe_download_audio(result, out_dir, args.max_downloads)
        print(f"Downloaded {downloaded} tracks to {out_dir / 'audio'}")

    print(f"Fetched {len(result)} tracks")
    print(f"Wrote {out_dir / 'songs_raw.json'} and {out_dir / 'songs_raw.csv'}")


if __name__ == "__main__":
    main()
