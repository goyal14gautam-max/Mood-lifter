from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Journey(Base):
    __tablename__ = 'journeys'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey('users.id', ondelete='CASCADE'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    mood_text: Mapped[str] = mapped_column(Text)
    current_mood: Mapped[dict] = mapped_column(JSON)
    target_mood: Mapped[dict] = mapped_column(JSON)
    phases: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(50), default='created')
    feedback: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    user = relationship('User', back_populates='journeys')
    playlist = relationship('Playlist', uselist=False, back_populates='journey', cascade='all, delete-orphan')


class Playlist(Base):
    __tablename__ = 'playlists'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    journey_id: Mapped[str] = mapped_column(String(36), ForeignKey('journeys.id', ondelete='CASCADE'), unique=True)
    songs: Mapped[list] = mapped_column(JSON)
    total_duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    journey = relationship('Journey', back_populates='playlist')
