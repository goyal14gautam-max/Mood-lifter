from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse, PlainTextResponse
from pydantic import ValidationError
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.core.metrics import metrics_store
from app.core.middleware import TraceMiddleware
from app.db.session import engine
from app.models.base import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.execute(text('PRAGMA foreign_keys=ON')) if engine.url.drivername.startswith('sqlite') else None
        await conn.run_sync(Base.metadata.create_all)
    yield


settings = get_settings()
configure_logging()
app = FastAPI(title=settings.app_name, version='0.1.0', lifespan=lifespan)

origins = [x.strip() for x in settings.cors_origins.split(',') if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)
app.add_middleware(TraceMiddleware)


@app.get('/health')
async def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/metrics')
async def metrics() -> PlainTextResponse:
    return PlainTextResponse(metrics_store.render_prometheus(), media_type='text/plain; version=0.0.4')


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> ORJSONResponse:
    return ORJSONResponse(
        status_code=exc.status_code,
        content={'error': {'code': exc.code, 'message': exc.message, 'suggestion': exc.suggestion}},
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> ORJSONResponse:
    return ORJSONResponse(
        status_code=exc.status_code,
        content={'error': {'code': 'HTTP_ERROR', 'message': str(exc.detail), 'suggestion': None}},
    )


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError) -> ORJSONResponse:
    return ORJSONResponse(
        status_code=422,
        content={
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Invalid request payload',
                'suggestion': 'Check required fields and value ranges',
            }
        },
    )
