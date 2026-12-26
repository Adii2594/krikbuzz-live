from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.match import Match


class Ball(TimestampMixin, Base):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq"),
        CheckConstraint("seq > 0 AND over_no >= 0 AND ball_no >= 1", name="position"),
        CheckConstraint("runs_bat >= 0 AND extra_runs >= 0", name="runs"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    seq: Mapped[int]
    game_no: Mapped[int]
    innings: Mapped[int]
    over_no: Mapped[int]
    ball_no: Mapped[int]
    striker: Mapped[str] = mapped_column(String(60))
    non_striker: Mapped[str] = mapped_column(String(60))
    bowler: Mapped[str] = mapped_column(String(60))
    runs_bat: Mapped[int] = mapped_column(default=0)
    extra_type: Mapped[str | None] = mapped_column(String(10))
    extra_runs: Mapped[int] = mapped_column(default=0)
    is_wicket: Mapped[bool] = mapped_column(default=False)
    wicket_type: Mapped[str | None] = mapped_column(String(20))
    dismissed: Mapped[str | None] = mapped_column(String(60))
    commentary: Mapped[str] = mapped_column(Text, default="")

    match: Mapped["Match"] = relationship(back_populates="balls")
