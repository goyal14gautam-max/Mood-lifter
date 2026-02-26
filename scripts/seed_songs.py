#!/usr/bin/env python3
import argparse
import asyncio
import json

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.models.base import Base
from app.models.song import Song


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument('--database-url', default='sqlite+aiosqlite:///./moodsong.db')
    parser.add_argument('--input', default='seed/out/songs_profiled.json')
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    rows = json.loads(open(args.input, 'r', encoding='utf-8').read())

    engine = create_async_engine(args.database_url, future=True)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with Session() as session:
        for row in rows:
            song = Song(
                title=row.get('title', 'Untitled'),
                artist=row.get('artist', 'Unknown Artist'),
                album=row.get('album'),
                duration_seconds=row.get('duration_seconds'),
                spotify_uri=row.get('spotify_uri'),
                album_art_url=row.get('album_art_url'),
                audio_features=row.get('audio_features'),
                emotional_profile=row.get('emotional_profile'),
                tags=row.get('tags', []),
            )
            session.add(song)
        await session.commit()

    await engine.dispose()
    print(f'Seeded {len(rows)} songs')


if __name__ == '__main__':
    asyncio.run(main())
