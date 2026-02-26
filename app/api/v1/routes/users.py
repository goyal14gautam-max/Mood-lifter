from sqlalchemy import select
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.journey import Playlist
from app.models.user import User
from app.services.journey_service import journey_service

router = APIRouter()


@router.get('/{user_id}/journeys')
async def user_journeys(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    if user_id != current_user.id:
        raise AppError(code='FORBIDDEN', message='Cannot access another user', status_code=403)

    journeys = await journey_service.list_user_journeys(db, user_id)
    payload = []
    for j in journeys:
        res = await db.execute(select(Playlist).where(Playlist.journey_id == j.id))
        playlist = res.scalar_one_or_none()
        payload.append(
            {
                'journey_id': j.id,
                'created_at': j.created_at,
                'status': j.status,
                'current_mood': j.current_mood,
                'target_mood': j.target_mood,
                'phases': j.phases,
                'playlist': {
                    'total_songs': len((playlist.songs if playlist else []) or []),
                    'total_duration_minutes': round(((playlist.total_duration_seconds if playlist else 0) or 0) / 60),
                },
            }
        )
    return {'journeys': payload}
