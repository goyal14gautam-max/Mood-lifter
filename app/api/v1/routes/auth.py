from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.services.auth_service import auth_service
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post('/register', response_model=TokenResponse)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        await auth_service.register(db, payload.email, payload.password)
        tokens = await auth_service.login(db, payload.email, payload.password)
        return TokenResponse(**tokens, expires_in=settings.access_token_expire_minutes * 60)
    except ValueError as exc:
        raise AppError(code='AUTH_REGISTER_FAILED', message=str(exc), status_code=400) from exc


@router.post('/login', response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        tokens = await auth_service.login(db, payload.email, payload.password)
        return TokenResponse(**tokens, expires_in=settings.access_token_expire_minutes * 60)
    except ValueError as exc:
        raise AppError(code='AUTH_LOGIN_FAILED', message=str(exc), status_code=401) from exc


@router.post('/refresh', response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        tokens = await auth_service.refresh(db, payload.refresh_token)
        return TokenResponse(**tokens, expires_in=settings.access_token_expire_minutes * 60)
    except ValueError as exc:
        raise AppError(code='AUTH_REFRESH_FAILED', message=str(exc), status_code=401) from exc
