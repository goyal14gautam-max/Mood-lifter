from __future__ import annotations

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str
    suggestion: str | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
