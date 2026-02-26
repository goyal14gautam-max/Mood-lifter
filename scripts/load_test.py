#!/usr/bin/env python3
import argparse
import asyncio
import statistics
import time

import httpx


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument('--base-url', default='http://127.0.0.1:8000')
    p.add_argument('--concurrency', type=int, default=50)
    p.add_argument('--requests', type=int, default=100)
    return p.parse_args()


async def run_one(client: httpx.AsyncClient, user_id: str, token: str, idx: int) -> float:
    body = {
        'user_id': user_id,
        'mood_text': f'I feel stressed and tired #{idx}, want to feel calm and energized',
        'preferences': {'duration_minutes': 30, 'genres': [], 'exclude_artists': []},
    }
    start = time.perf_counter()
    r = await client.post('/api/v1/journey/create', json=body, headers={'Authorization': f'Bearer {token}'})
    r.raise_for_status()
    return (time.perf_counter() - start) * 1000


async def main() -> None:
    args = parse_args()
    async with httpx.AsyncClient(base_url=args.base_url, timeout=60) as client:
        email = f'load-{int(time.time())}@example.com'
        reg = await client.post('/api/v1/auth/register', json={'email': email, 'password': 'password123'})
        reg.raise_for_status()
        data = reg.json()
        token = data['access_token']

        # decode user id by calling journeys endpoint with bogus then reading token not needed here,
        # but create endpoint needs user_id; fetch from JWT-like structure is avoided for dependency simplicity.
        # use login->decode from token payload format assumptions omitted, so ask API with small helper call.
        # We use /api/v1/user/{id}/journeys requires id; not available directly, so extract from JWT payload.
        import base64
        import json

        payload_part = token.split('.')[1]
        payload_part += '=' * (-len(payload_part) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_part.encode()).decode())
        user_id = payload['sub']

        sem = asyncio.Semaphore(args.concurrency)
        latencies = []

        async def worker(i: int) -> None:
            async with sem:
                lat = await run_one(client, user_id, token, i)
                latencies.append(lat)

        await asyncio.gather(*(worker(i) for i in range(args.requests)))

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[int(len(latencies) * 0.95) - 1]
    p99 = latencies[int(len(latencies) * 0.99) - 1]
    print(f'requests={len(latencies)} p50_ms={p50:.2f} p95_ms={p95:.2f} p99_ms={p99:.2f}')


if __name__ == '__main__':
    asyncio.run(main())
