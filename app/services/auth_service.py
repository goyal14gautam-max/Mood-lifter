from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import RefreshToken, User
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_token,
    verify_password,
    decode_token,
)


class AuthService:
    async def register(self, db: AsyncSession, email: str, password: str) -> User:
        exists = await db.execute(select(User).where(User.email == email))
        if exists.scalar_one_or_none():
            raise ValueError('email already registered')

        user = User(email=email, hashed_password=hash_password(password), preferences=None)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def login(self, db: AsyncSession, email: str, password: str) -> dict:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.hashed_password):
            raise ValueError('invalid credentials')

        access = create_access_token(user.id)
        refresh, expires_at = create_refresh_token(user.id)

        token_row = RefreshToken(user_id=user.id, token_hash=hash_token(refresh), expires_at=expires_at)
        db.add(token_row)
        await db.commit()
        return {'access_token': access, 'refresh_token': refresh}

    async def refresh(self, db: AsyncSession, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload.get('type') != 'refresh':
            raise ValueError('invalid token type')

        token_hash = hash_token(refresh_token)
        found = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        refresh_row = found.scalar_one_or_none()
        if refresh_row is None:
            raise ValueError('refresh token revoked')

        user_id = payload.get('sub')
        access = create_access_token(user_id)
        new_refresh, expires_at = create_refresh_token(user_id)

        await db.execute(delete(RefreshToken).where(RefreshToken.id == refresh_row.id))
        db.add(RefreshToken(user_id=user_id, token_hash=hash_token(new_refresh), expires_at=expires_at))
        await db.commit()
        return {'access_token': access, 'refresh_token': new_refresh}


auth_service = AuthService()
