import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Ball(Base):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        Index("ix_balls_match_seq", "match_id", "seq"),
        Index("ix_balls_match_innings_over", "match_id", "innings", "over_number"),
        CheckConstraint("runs >= 0", name="ck_balls_runs_non_negative"),
        CheckConstraint("extras >= 0", name="ck_balls_extras_non_negative"),
        CheckConstraint("wickets >= 0", name="ck_balls_wickets_non_negative"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    seq = Column(Integer, nullable=False)
    innings = Column(Integer, nullable=False)
    over_number = Column(Integer, nullable=False)
    ball_number = Column(Integer, nullable=False)
    runs = Column(Integer, nullable=False, default=0)
    extras = Column(Integer, nullable=False, default=0)
    extra_type = Column(String(20), nullable=True)  # wide, no_ball, bye, leg_bye
    wickets = Column(Integer, nullable=False, default=0)
    is_legal = Column(Boolean, nullable=False, default=True)
    batter_name = Column(String(100), nullable=True)
    non_striker_name = Column(String(100), nullable=True)
    bowler_name = Column(String(100), nullable=True)
    wicket_player = Column(String(100), nullable=True)
    wicket_kind = Column(String(40), nullable=True)
    commentary = Column(Text, nullable=False, default="")
    commentary_source = Column(String(20), nullable=False, default="fallback")
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

    match = relationship("Match", back_populates="balls")
