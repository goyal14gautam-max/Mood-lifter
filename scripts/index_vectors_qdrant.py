#!/usr/bin/env python3
import argparse
import json
from typing import Iterable

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='seed/out/songs_seed.ndjson')
    parser.add_argument('--url', default='local://./qdrant_local')
    parser.add_argument('--collection', default='songs')
    return parser.parse_args()


def vector_from_song(song: dict) -> list[float]:
    emo = song.get('emotional_profile', {}) or {}
    af = song.get('audio_features', {}) or {}
    return [
        float(emo.get('valence', 0.0)),
        float(emo.get('arousal', 0.0)),
        float(emo.get('dominance', 0.5)),
        float(af.get('energy', 0.5)),
        float(af.get('danceability', 0.5)),
        min(float(af.get('tempo', 100.0)) / 200.0, 1.0),
    ]


def load_rows(path: str) -> Iterable[dict]:
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def main() -> None:
    args = parse_args()
    if args.url.startswith('local://'):
        path = args.url.replace('local://', '', 1)
        client = QdrantClient(path=path)
    else:
        client = QdrantClient(url=args.url)

    if not client.collection_exists(args.collection):
        client.create_collection(
            collection_name=args.collection,
            vectors_config=VectorParams(size=6, distance=Distance.COSINE),
        )

    points = []
    for row in load_rows(args.input):
        points.append(
            PointStruct(
                id=row['id'],
                vector=vector_from_song(row),
                payload={
                    'title': row.get('title'),
                    'artist': row.get('artist'),
                    'tags': row.get('tags', []),
                    'emotional_profile': row.get('emotional_profile', {}),
                    'audio_features': row.get('audio_features', {}),
                },
            )
        )

    if points:
        client.upsert(collection_name=args.collection, points=points)
    print(f'Indexed {len(points)} songs into {args.collection}')


if __name__ == '__main__':
    main()
