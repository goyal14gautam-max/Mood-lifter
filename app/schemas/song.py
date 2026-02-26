from pydantic import BaseModel, Field


class SongSearchResponse(BaseModel):
    songs: list[dict]


class SongSearchQuery(BaseModel):
    valence: float = Field(ge=-1, le=1)
    arousal: float = Field(ge=0, le=1)
    dominance: float = Field(ge=0, le=1)
    limit: int = Field(default=20, ge=1, le=100)
