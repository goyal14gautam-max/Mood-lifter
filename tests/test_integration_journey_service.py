import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.models.base import Base
from app.models.song import Song
from app.models.user import User
from app.services.journey_service import journey_service


@pytest.mark.asyncio
async def test_create_journey_end_to_end() -> None:
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with Session() as session:
        session.add(User(id='00000000-0000-0000-0000-000000000001', email='test@example.com', hashed_password='x'))
        session.add_all(
            [
                Song(
                    title='Calm Drift',
                    artist='Artist A',
                    album='A',
                    duration_seconds=210,
                    audio_features={'tempo': 88, 'energy': 0.3, 'danceability': 0.2},
                    emotional_profile={'valence': -0.2, 'arousal': 0.25, 'dominance': 0.3},
                    tags=['ambient', 'calm'],
                ),
                Song(
                    title='Focus Rise',
                    artist='Artist B',
                    album='B',
                    duration_seconds=220,
                    audio_features={'tempo': 112, 'energy': 0.65, 'danceability': 0.55},
                    emotional_profile={'valence': 0.45, 'arousal': 0.6, 'dominance': 0.7},
                    tags=['indie', 'focused'],
                ),
                Song(
                    title='Bright Pulse',
                    artist='Artist C',
                    album='C',
                    duration_seconds=205,
                    audio_features={'tempo': 125, 'energy': 0.8, 'danceability': 0.7},
                    emotional_profile={'valence': 0.65, 'arousal': 0.75, 'dominance': 0.8},
                    tags=['energetic', 'uplift'],
                ),
            ]
        )
        await session.commit()

        journey = await journey_service.create_journey(
            db=session,
            user_id='00000000-0000-0000-0000-000000000001',
            mood_text='I feel exhausted and overwhelmed and want to feel calm and energized',
            preferences={'duration_minutes': 30, 'genres': [], 'exclude_artists': []},
        )

        assert journey.id
        assert isinstance(journey.phases, list)
        assert len(journey.phases) >= 3

    await engine.dispose()
