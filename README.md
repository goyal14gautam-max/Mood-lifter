# MoodSong Backend (MVP)

Production-oriented FastAPI backend for emotional music journeys.

## Implemented

- FastAPI async API (`/api/v1`)
- JWT auth with refresh tokens
- Core journey pipeline:
  - emotion parsing (deterministic fallback + agent hook)
  - journey phase generation
  - song retrieval by VAD distance
  - playlist sequencing
- PostgreSQL/SQLite compatible SQLAlchemy models
- Redis cache wrapper (graceful when Redis unavailable)
- Redis-backed rate limiting with in-memory fallback
- Standardized JSON error envelope
- `/metrics` endpoint with Prometheus text format counters
- Alembic migration scaffold
- Docker + docker-compose (api + postgres + redis + qdrant)
- Seed pipeline (legal CC/public-domain catalog)
- Unit + integration tests for core logic

## Endpoints

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/journey/create`
- `GET /api/v1/journey/{journey_id}`
- `POST /api/v1/journey/{journey_id}/feedback`
- `GET /api/v1/user/{user_id}/journeys`
- `GET /api/v1/songs/search`

## Local Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Seed Songs

Use the included legal-source pipeline:

```bash
cd seed
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python fetch_cc_songs.py --target-count 500 --max-pages 20
python profile_songs.py --input out/songs_raw.json --output out/songs_profiled.json
cd ..
python scripts/seed_songs.py --input seed/out/songs_profiled.json
python scripts/index_vectors_qdrant.py --input seed/out/songs_seed.ndjson --url local://./qdrant_local --collection songs
```

## Docker

```bash
docker compose up --build
```

## Tests

```bash
pytest
```

Load test:

```bash
python3 scripts/load_test.py --concurrency 50 --requests 100
```

## Notes

- LLM agents are implemented with OpenAI/Anthropic calls and deterministic fallbacks when unavailable.
- Qdrant lookup is attempted first; SQL ranking is used as graceful fallback.
- Default local mode uses `QDRANT_URL=local://./qdrant_local` so vector search works even without Docker.
