from sqlalchemy import select
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, rate_limit_guard
from app.core.errors import AppError
from app.db.session import get_db
from app.models.journey import Playlist
from app.models.user import User
from app.schemas.journey import JourneyCreateRequest, JourneyCreateResponse, JourneyFeedbackRequest
from app.services.journey_service import journey_service

router = APIRouter()


def _build_response(journey, playlist: Playlist) -> JourneyCreateResponse:
    songs = playlist.songs or []
    total_duration_minutes = max(1, round((playlist.total_duration_seconds or 0) / 60))

    return JourneyCreateResponse(
        journey_id=journey.id,
        created_at=journey.created_at,
        current_mood=journey.current_mood,
        target_mood=journey.target_mood,
        phases=journey.phases,
        playlist={
            'total_songs': len(songs),
            'total_duration_minutes': total_duration_minutes,
            'songs': songs,
        },
    )


@router.post('/create', response_model=JourneyCreateResponse, dependencies=[Depends(rate_limit_guard)])
async def create_journey(
    payload: JourneyCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JourneyCreateResponse:
    if payload.user_id != current_user.id:
        raise AppError(code='FORBIDDEN', message='Cannot create journey for another user', status_code=403)

    journey = await journey_service.create_journey(
        db,
        user_id=payload.user_id,
        mood_text=payload.mood_text,
        preferences=payload.preferences.model_dump(),
    )
    await db.refresh(journey, attribute_names=['playlist'])
    return _build_response(journey, journey.playlist)


@router.get('/{journey_id}', response_model=JourneyCreateResponse)
async def get_journey(
    journey_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JourneyCreateResponse:
    journey = await journey_service.get_journey(db, journey_id)
    if not journey or journey.user_id != current_user.id:
        raise AppError(code='JOURNEY_NOT_FOUND', message='Journey not found', status_code=404)

    playlist_result = await db.execute(select(Playlist).where(Playlist.journey_id == journey.id))
    playlist = playlist_result.scalar_one_or_none()
    if playlist is None:
        raise AppError(code='PLAYLIST_NOT_FOUND', message='Playlist not found', status_code=404)
    return _build_response(journey, playlist)


@router.post('/{journey_id}/feedback')
async def add_feedback(
    journey_id: str,
    payload: JourneyFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    journey = await journey_service.get_journey(db, journey_id)
    if not journey or journey.user_id != current_user.id:
        raise AppError(code='JOURNEY_NOT_FOUND', message='Journey not found', status_code=404)

    updated = await journey_service.add_feedback(db, journey_id, payload.model_dump())
    return {'journey_id': updated.id, 'status': updated.status, 'feedback': updated.feedback}
