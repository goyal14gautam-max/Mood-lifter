from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.song import Song
from app.services.cache import cache_service
from app.services.vector_service import vector_service
from app.utils.vad import calculate_emotional_distance


class MusicRetrievalService:
    async def retrieve_for_phase(
        self,
        db: AsyncSession,
        phase: dict,
        song_count: int,
        excluded_artists: set[str],
        preferred_genres: list[str],
    ) -> list[Song]:
        target = phase['emotion_target']
        cache_key = f"phase:songs:{phase['phase_number']}:{target['valence']}:{target['arousal']}:{target['dominance']}"
        cached_ids = await cache_service.get_json(cache_key)
        if cached_ids:
            rows = await db.execute(select(Song).where(Song.id.in_(cached_ids)))
            songs = rows.scalars().all()
            if songs:
                return songs[:song_count]

        try:
            vector_ids = await vector_service.search_song_ids(target, max(song_count * 5, song_count))
            if vector_ids:
                rows = await db.execute(select(Song).where(Song.id.in_(vector_ids)))
                vector_songs = rows.scalars().all()
                if vector_songs:
                    ordered_map = {song.id: song for song in vector_songs}
                    ordered = [ordered_map[sid] for sid in vector_ids if sid in ordered_map]
                    filtered = [s for s in ordered if s.artist not in excluded_artists]
                    if filtered:
                        out = filtered[:song_count]
                        await cache_service.set_json(cache_key, [s.id for s in out], 3600)
                        return out
        except Exception:
            pass

        rows = await db.execute(select(Song))
        songs = rows.scalars().all()

        ranked: list[tuple[float, Song]] = []
        for song in songs:
            if song.artist in excluded_artists:
                continue
            if preferred_genres and song.tags:
                tags_set = set(song.tags if isinstance(song.tags, list) else [])
                if not tags_set.intersection(set(preferred_genres)):
                    continue
            profile = song.emotional_profile or {}
            if not isinstance(profile, dict) or 'valence' not in profile or 'arousal' not in profile:
                continue
            distance = calculate_emotional_distance(profile, target)
            ranked.append((distance, song))

        ranked.sort(key=lambda x: x[0])
        selected = [s for _, s in ranked[: max(song_count * 3, song_count)]]
        dedup: list[Song] = []
        seen_artists = set(excluded_artists)
        for s in selected:
            if s.artist in seen_artists:
                continue
            dedup.append(s)
            seen_artists.add(s.artist)
            if len(dedup) >= song_count:
                break

        out = dedup if dedup else selected[:song_count]
        if len(out) < song_count:
            # Graceful degradation: pad with generic available songs.
            fallback_rows = await db.execute(select(Song))
            fallback = []
            used = {s.id for s in out}
            for s in fallback_rows.scalars().all():
                if s.id in used or s.artist in excluded_artists:
                    continue
                fallback.append(s)
                if len(out) + len(fallback) >= song_count:
                    break
            out.extend(fallback)
        await cache_service.set_json(cache_key, [s.id for s in out], 3600)
        return out


music_retrieval_service = MusicRetrievalService()
