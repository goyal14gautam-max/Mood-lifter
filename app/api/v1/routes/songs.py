from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.song import Song
from app.models.user import User
from app.schemas.song import SongSearchQuery
from app.utils.vad import calculate_emotional_distance

router = APIRouter()


@router.get('/search')
async def search_songs(
    valence: float,
    arousal: float,
    dominance: float,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    _ = SongSearchQuery(valence=valence, arousal=arousal, dominance=dominance, limit=limit)
    target = {'valence': valence, 'arousal': arousal, 'dominance': dominance}

    result = await db.execute(select(Song))
    songs = result.scalars().all()

    ranked = []
    for song in songs:
        profile = song.emotional_profile if isinstance(song.emotional_profile, dict) else None
        if not profile:
            continue
        distance = calculate_emotional_distance(profile, target)
        ranked.append((distance, song))

    ranked.sort(key=lambda x: x[0])
    out = []
    for dist, song in ranked[:limit]:
        out.append(
            {
                'song_id': song.id,
                'title': song.title,
                'artist': song.artist,
                'duration_seconds': song.duration_seconds,
                'audio_features': song.audio_features,
                'emotional_profile': song.emotional_profile,
                'distance': round(dist, 6),
            }
        )

    return {'songs': out, 'count': len(out)}
