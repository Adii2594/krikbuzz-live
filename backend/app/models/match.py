import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint(
            "status IN ('upcoming', 'live', 'innings_break', 'completed')",
            name="ck_matches_status",
        ),
        CheckConstraint("current_innings IN (1, 2)", name="ck_matches_innings"),
    )

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False)
    series_name = Column(String(200), nullable=True)
    venue = Column(String(200), nullable=True)
    format = Column(String(20), nullable=False, default="T20")
    team_a = Column(String(100), nullable=False)
    team_a_short = Column(String(10), nullable=False)
    team_b = Column(String(100), nullable=False)
    team_b_short = Column(String(10), nullable=False)
    overs_limit = Column(Integer, nullable=False, default=20)
    status = Column(String(30), nullable=False, default="upcoming", index=True)
    current_innings = Column(Integer, nullable=False, default=1)
    toss_info = Column(String(255), nullable=True)
    result_text = Column(String(255), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    # Highest ball seq used before the last replay, so seq never restarts.
    last_seq = Column(Integer, nullable=False, default=0, server_default="0")
    team_a_players = Column(JSON, nullable=False, default=list)
    team_b_players = Column(JSON, nullable=False, default=list)
    start_time = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    innings = relationship(
        "MatchInnings",
        back_populates="match",
        cascade="all, delete-orphan",
        order_by="MatchInnings.innings_number",
    )
    balls = relationship("Ball", back_populates="match", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="match", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="match", cascade="all, delete-orphan")


class MatchInnings(Base):
    __tablename__ = "match_innings"
    __table_args__ = (
        UniqueConstraint("match_id", "innings_number", name="uq_match_innings_number"),
        CheckConstraint("innings_number IN (1, 2)", name="ck_innings_number"),
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_innings_status",
        ),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    innings_number = Column(Integer, nullable=False)
    batting_team = Column(String(100), nullable=False)
    bowling_team = Column(String(100), nullable=False)
    total_runs = Column(Integer, nullable=False, default=0)
    total_wickets = Column(Integer, nullable=False, default=0)
    legal_balls = Column(Integer, nullable=False, default=0)
    extras_total = Column(Integer, nullable=False, default=0)
    target = Column(Integer, nullable=True)
    status = Column(String(30), nullable=False, default="not_started")
    striker_name = Column(String(100), nullable=True)
    non_striker_name = Column(String(100), nullable=True)
    current_bowler = Column(String(100), nullable=True)
    partnership_runs = Column(Integer, nullable=False, default=0)
    partnership_balls = Column(Integer, nullable=False, default=0)

    match = relationship("Match", back_populates="innings")
