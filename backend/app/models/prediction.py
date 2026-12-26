import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over_number",
            name="uq_predictions_user_match_innings_over",
        ),
        Index("ix_predictions_match_innings_over", "match_id", "innings", "over_number"),
        CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name="ck_predictions_bucket"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    innings = Column(Integer, nullable=False)
    over_number = Column(Integer, nullable=False)
    bucket = Column(String(10), nullable=False)
    actual_runs = Column(Integer, nullable=True)
    actual_bucket = Column(String(10), nullable=True)
    points = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending | scored
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
    scored_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="predictions")
    match = relationship("Match", back_populates="predictions")


class OverScore(Base):
    """Tracks completed overs that have already been scored to guarantee idempotency."""

    __tablename__ = "over_scores"
    __table_args__ = (
        UniqueConstraint("match_id", "innings", "over_number", name="uq_over_scores_match_innings_over"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    match_id = Column(String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
    innings = Column(Integer, nullable=False)
    over_number = Column(Integer, nullable=False)
    total_runs = Column(Integer, nullable=False)
    bucket = Column(String(10), nullable=False)
    scored_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
