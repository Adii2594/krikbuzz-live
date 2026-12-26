from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.ball import Ball
from app.models.prediction import OverScore, Prediction

BUCKET_ORDER = {"0-5": 0, "6-10": 1, "11+": 2}


def runs_to_bucket(runs: int) -> str:
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


def calculate_prediction_points(predicted_bucket: str, actual_bucket: str) -> int:
    if predicted_bucket == actual_bucket:
        return 10
    p_idx = BUCKET_ORDER.get(predicted_bucket)
    a_idx = BUCKET_ORDER.get(actual_bucket)
    if p_idx is not None and a_idx is not None and abs(p_idx - a_idx) == 1:
        return 3
    return 0


def has_over_started(db: Session, match_id: str, innings: int, over_number: int) -> bool:
    exists = (
        db.query(Ball.id)
        .filter(
            Ball.match_id == match_id,
            Ball.innings == innings,
            Ball.over_number == over_number,
        )
        .first()
    )
    return exists is not None


def score_completed_over(
    db: Session,
    match_id: str,
    innings: int,
    over_number: int,
) -> Optional[dict]:
    """
    Idempotently scores all pending predictions for a completed over.
    Uses the unique constraint on OverScore to guarantee points are never awarded twice.
    """
    existing_score = (
        db.query(OverScore)
        .filter(
            OverScore.match_id == match_id,
            OverScore.innings == innings,
            OverScore.over_number == over_number,
        )
        .first()
    )
    if existing_score is not None:
        return None

    balls = (
        db.query(Ball)
        .filter(
            Ball.match_id == match_id,
            Ball.innings == innings,
            Ball.over_number == over_number,
        )
        .all()
    )
    if not balls:
        return None

    total_runs = sum(b.runs + b.extras for b in balls)
    actual_bucket = runs_to_bucket(total_runs)
    now = datetime.now(timezone.utc)

    try:
        with db.begin_nested():
            over_score = OverScore(
                match_id=match_id,
                innings=innings,
                over_number=over_number,
                total_runs=total_runs,
                bucket=actual_bucket,
                scored_at=now,
            )
            db.add(over_score)
            db.flush()

            pending = (
                db.query(Prediction)
                .filter(
                    Prediction.match_id == match_id,
                    Prediction.innings == innings,
                    Prediction.over_number == over_number,
                    Prediction.status == "pending",
                )
                .all()
            )
            scored_count = 0
            for pred in pending:
                pred.actual_runs = total_runs
                pred.actual_bucket = actual_bucket
                pred.points = calculate_prediction_points(pred.bucket, actual_bucket)
                pred.status = "scored"
                pred.scored_at = now
                scored_count += 1
        db.commit()
    except IntegrityError:
        db.rollback()
        return None

    return {
        "match_id": match_id,
        "innings": innings,
        "over_number": over_number,
        "total_runs": total_runs,
        "actual_bucket": actual_bucket,
        "predictions_scored": scored_count,
    }
