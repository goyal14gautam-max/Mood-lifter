from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.journey import Journey, Playlist
from app.models.song import Song
from app.services.cache import cache_service
from app.services.emotion_service import emotion_service
from app.services.journey_planner_service import journey_planner_service
from app.services.music_retrieval_service import music_retrieval_service
from app.services.playlist_curator_service import playlist_curator_service


class JourneyService:
    async def create_journey(self, db: AsyncSession, user_id: str, mood_text: str, preferences: dict) -> Journey:
        emotion = await emotion_service.parse_mood_text(mood_text)
        current = emotion['current_state']
        target = emotion['target_state']

        planner = await journey_planner_service.generate_phases_async(current, target, preferences['duration_minutes'])
        phases = planner['phases']

        phase_targets: dict[int, dict] = {}
        phase_song_chunks: list[dict] = []
        exclude = set(preferences.get('exclude_artists', []))
        genres = preferences.get('genres', [])

        for phase in phases:
            phase_targets[phase['phase_number']] = phase['emotion_target']
            count = max(2, round(phase['duration_minutes'] / 3.25))
            songs = await music_retrieval_service.retrieve_for_phase(
                db=db,
                phase=phase,
                song_count=count,
                excluded_artists=exclude,
                preferred_genres=genres,
            )
            song_payloads = [self._song_to_payload(song, phase['phase_number']) for song in songs]
            phase_song_chunks.append({'phase': phase['phase_number'], 'songs': song_payloads})
            exclude.update(song.artist for song in songs)

        ordered_songs = playlist_curator_service.curate(phase_song_chunks, phase_targets)
        total_duration = sum(int(song.get('duration_seconds', 0)) for song in ordered_songs)

        current_label = ' & '.join(current['emotions']).title()
        target_label = ' & '.join(target['emotions']).title()

        journey = Journey(
            user_id=user_id,
            mood_text=mood_text,
            current_mood={**current, 'label': current_label},
            target_mood={**target, 'label': target_label},
            phases=phases,
            status='created',
        )
        db.add(journey)
        await db.flush()

        playlist = Playlist(journey_id=journey.id, songs=ordered_songs, total_duration_seconds=total_duration)
        db.add(playlist)
        await db.commit()
        await db.refresh(journey)
        await cache_service.set_json(f'journey:{journey.id}', {'id': journey.id}, 3600)
        await cache_service.set_json(f'user:{user_id}:journeys', None, 1)
        return journey

    async def get_journey(self, db: AsyncSession, journey_id: str) -> Journey | None:
        cached = await cache_service.get_json(f'journey:{journey_id}')
        if cached and cached.get('id') == journey_id:
            result = await db.execute(select(Journey).where(Journey.id == journey_id))
            return result.scalar_one_or_none()
        result = await db.execute(select(Journey).where(Journey.id == journey_id))
        journey = result.scalar_one_or_none()
        if journey:
            await cache_service.set_json(f'journey:{journey_id}', {'id': journey.id}, 3600)
        return journey

    async def list_user_journeys(self, db: AsyncSession, user_id: str) -> list[Journey]:
        key = f'user:{user_id}:journeys'
        cached_ids = await cache_service.get_json(key)
        if isinstance(cached_ids, list) and cached_ids:
            result = await db.execute(select(Journey).where(Journey.id.in_(cached_ids)).order_by(Journey.created_at.desc()))
            return list(result.scalars().all())
        result = await db.execute(select(Journey).where(Journey.user_id == user_id).order_by(Journey.created_at.desc()))
        journeys = list(result.scalars().all())
        await cache_service.set_json(key, [j.id for j in journeys], 24 * 3600)
        return journeys

    async def add_feedback(self, db: AsyncSession, journey_id: str, payload: dict) -> Journey | None:
        journey = await self.get_journey(db, journey_id)
        if not journey:
            return None

        feedback = dict(journey.feedback or {})
        feedback.update(payload)
        feedback['updated_at'] = datetime.utcnow().isoformat()
        journey.feedback = feedback
        journey.status = 'completed' if payload.get('completed') else journey.status
        await db.commit()
        await db.refresh(journey)
        await cache_service.set_json(f'journey:{journey_id}', {'id': journey.id}, 3600)
        return journey

    @staticmethod
    def _song_to_payload(song: Song, phase_number: int) -> dict:
        return {
            'song_id': song.id,
            'phase': phase_number,
            'title': song.title,
            'artist': song.artist,
            'duration_seconds': int(song.duration_seconds or 0),
            'album_art_url': song.album_art_url,
            'spotify_uri': song.spotify_uri,
            'audio_features': song.audio_features if isinstance(song.audio_features, dict) else {},
            'emotional_profile': song.emotional_profile if isinstance(song.emotional_profile, dict) else {},
        }


journey_service = JourneyService()
