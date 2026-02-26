from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class Preferences(BaseModel):
    duration_minutes: int = Field(default=45, ge=10, le=180)
    genres: list[str] = Field(default_factory=list)
    exclude_artists: list[str] = Field(default_factory=list)


class JourneyCreateRequest(BaseModel):
    user_id: str
    mood_text: str = Field(min_length=5, max_length=2000)
    preferences: Preferences = Field(default_factory=Preferences)


class MoodState(BaseModel):
    label: str
    valence: float
    arousal: float
    dominance: float | None = None
    emotions: list[str]
    intensity: float | None = None

    @field_validator('valence')
    @classmethod
    def validate_valence(cls, value: float) -> float:
        if value < -1 or value > 1:
            raise ValueError('valence must be in [-1, 1]')
        return value

    @field_validator('arousal', 'dominance', 'intensity')
    @classmethod
    def validate_unit_scale(cls, value: float | None) -> float | None:
        if value is None:
            return value
        if value < 0 or value > 1:
            raise ValueError('value must be in [0, 1]')
        return value


class JourneyPhase(BaseModel):
    phase_number: int
    name: str
    description: str
    color: str
    duration_minutes: int
    emotion_target: dict | None = None


class SongOut(BaseModel):
    song_id: str
    phase: int
    title: str
    artist: str
    duration_seconds: int
    album_art_url: str | None = None
    spotify_uri: str | None = None
    emotional_profile: dict


class PlaylistOut(BaseModel):
    total_songs: int
    total_duration_minutes: int
    songs: list[SongOut]


class JourneyCreateResponse(BaseModel):
    journey_id: str
    created_at: datetime
    current_mood: MoodState
    target_mood: MoodState
    phases: list[JourneyPhase]
    playlist: PlaylistOut


class JourneyFeedbackRequest(BaseModel):
    rating: float = Field(ge=0, le=5)
    completed: bool
    feedback_text: str | None = None
    mood_after: str | None = None
