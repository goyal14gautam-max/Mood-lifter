from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.services.cache import cache_service
from app.utils.security import decode_token

settings = get_settings()
_rate_bucket: dict[str, list[datetime]] = defaultdict(list)


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith('bearer '):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing bearer token')

    token = authorization.split(' ', 1)[1]
    try:
        payload = decode_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token') from exc
    if payload.get('type') != 'access':
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token type')

    user_id = payload.get('sub')
    rows = await db.execute(select(User).where(User.id == user_id))
    user = rows.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')
    return user


async def rate_limit_guard(user: User = Depends(get_current_user)) -> None:
    now = datetime.now(timezone.utc)
    hour_bucket = now.strftime('%Y%m%d%H')
    redis_key = f'rl:{user.id}:{hour_bucket}'
    try:
        client = await cache_service.client()
        count = await client.incr(redis_key)
        if count == 1:
            await client.expire(redis_key, 3600)
        if count > settings.rate_limit_per_hour:
            raise HTTPException(status_code=429, detail='Rate limit exceeded')
        return
    except HTTPException:
        raise
    except Exception:
        pass

    bucket = _rate_bucket[user.id]
    cutoff = now.timestamp() - 3600
    bucket[:] = [t for t in bucket if t.timestamp() >= cutoff]
    if len(bucket) >= settings.rate_limit_per_hour:
        raise HTTPException(status_code=429, detail='Rate limit exceeded')
    bucket.append(now)
