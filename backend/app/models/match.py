from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.ball import Ball
    from app.models.chat_message import ChatMessage
    from app.models.prediction import Prediction


class Match(TimestampMixin, Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("status IN ('scheduled', 'live', 'paused', 'completed')", name="status"),
        CheckConstraint("wickets BETWEEN 0 AND 10", name="wickets"),
        CheckConstraint("runs >= 0 AND legal_balls >= 0 AND last_seq >= 0", name="totals"),
        CheckConstraint("innings IN (1, 2)", name="innings"),
    )

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    team_a: Mapped[str] = mapped_column(String(60))
    team_b: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(10), default="scheduled")
    overs_limit: Mapped[int] = mapped_column(default=20)
    game_no: Mapped[int] = mapped_column(default=1)
    innings: Mapped[int] = mapped_column(default=1)
    runs: Mapped[int] = mapped_column(default=0)
    wickets: Mapped[int] = mapped_column(default=0)
    legal_balls: Mapped[int] = mapped_column(default=0)
    target: Mapped[int | None]
    last_seq: Mapped[int] = mapped_column(default=0)

    balls: Mapped[list["Ball"]] = relationship(
        back_populates="match", cascade="all, delete-orphan", order_by="Ball.seq"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
