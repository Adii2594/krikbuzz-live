from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.match import Match
    from app.models.user import User


class Prediction(TimestampMixin, Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("user_id", "match_id", "game_no", "innings", "over_no"),
        CheckConstraint("runs_bucket IN ('0-5', '6-10', '11+')", name="runs_bucket"),
        CheckConstraint("points >= 0 AND over_no >= 0", name="points"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    game_no: Mapped[int]
    innings: Mapped[int]
    over_no: Mapped[int]
    runs_bucket: Mapped[str] = mapped_column(String(5))
    wicket_guess: Mapped[bool]
    points: Mapped[int] = mapped_column(default=0)
    is_settled: Mapped[bool] = mapped_column(default=False)

    user: Mapped["User"] = relationship(back_populates="predictions")
    match: Mapped["Match"] = relationship(back_populates="predictions")
