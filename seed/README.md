# MoodSong Seed Pipeline (No Spotify Required)

This pipeline gives you a legal, reproducible seed dataset without Spotify API.

It does three steps:
1. Fetch Creative Commons/Public Domain audio metadata from Internet Archive
2. Infer emotional and audio profiles for each song
3. Generate seed files for Postgres + vector ingest

## Setup

```bash
cd seed
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 1) Fetch legal catalog (metadata + optional downloads)

```bash
python fetch_cc_songs.py --target-count 500 --max-pages 20
```

Optional audio download:

```bash
python fetch_cc_songs.py --target-count 500 --max-pages 20 --download-audio --max-downloads 120
```

Output:
- `seed/out/songs_raw.json`
- `seed/out/songs_raw.csv`
- optional `seed/out/audio/*`

## 2) Profile songs

```bash
python profile_songs.py --input out/songs_raw.json --output out/songs_profiled.json
```

Adds:
- `emotional_profile` (valence/arousal/dominance)
- `audio_features` (energy/tempo/danceability)
- `embedding_text` (input text for embedding generation)

## 3) Build DB seed files

```bash
python build_seed_files.py --input out/songs_profiled.json --sql-out out/songs_seed.sql --ndjson-out out/songs_seed.ndjson
```

Outputs:
- `out/songs_seed.sql` for direct `songs` table inserts
- `out/songs_seed.ndjson` for vector index ingestion pipeline

## Example import

```bash
psql "$DATABASE_URL" -f out/songs_seed.sql
```

## Notes

- This intentionally avoids downloading copyrighted tracks from commercial catalogs.
- The profiler is heuristic for MVP. Replace with real audio/lyric analysis as you add providers.
- `track_url` points to legal source URLs you can stream/proxy from approved providers.
