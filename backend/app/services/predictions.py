"""Prediction locking and scoring. Overs are 0-based here, 1-based in the API."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ball, Match, Prediction
from app.simulator.rules import is_legal, summarise

BUCKETS = ["0-5", "6-10", "11+"]


def bucket_for(runs: int) -> str:
    return "0-5" if runs <= 5 else "6-10" if runs <= 10 else "11+"


def points_for(predicted: str, actual: str) -> int:
    distance = abs(BUCKETS.index(predicted) - BUCKETS.index(actual))
    return {0: 10, 1: 3}.get(distance, 0)


def innings_finished(match: Match, balls: list[Ball]) -> bool:
    score = summarise(balls)
    return (
        score["wickets"] >= 10
        or score["legal_balls"] >= match.overs_limit * 6
        or (match.target is not None and score["runs"] >= match.target)
    )


def settle(db: Session, match: Match, balls: list[Ball]) -> None:
    """Scores finished overs of the current innings. Safe to run any number of times."""
    ended = innings_finished(match, balls)
    pending = db.scalars(
        select(Prediction).where(
            Prediction.match_id == match.id,
            Prediction.game_no == match.game_no,
            Prediction.innings == match.innings,
            Prediction.is_settled.is_(False),
        )
    )
    for prediction in pending:
        over = [b for b in balls if b.over_no == prediction.over_no]
        complete = sum(is_legal(b) for b in over) == 6
        if not (complete or ended):
            continue
        if over:  # an over cut short by the innings ending is scored as bowled
            runs = sum(b.runs_bat + b.extra_runs for b in over)
            prediction.points = points_for(prediction.runs_bucket, bucket_for(runs))
        prediction.is_settled = True  # an over never bowled is void: 0 points
