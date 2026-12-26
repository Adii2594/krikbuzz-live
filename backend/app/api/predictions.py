from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_fan
from app.api.matches import find_match
from app.db.session import get_db
from app.models import Ball, Match, Prediction, User
from app.schemas.fan import (
    Leaderboard, LeaderboardEntry, MyPredictions, PredictionCreate, PredictionOut,
)
from app.services.predictions import innings_finished
from app.simulator.engine import innings_balls
from app.simulator.lock import match_lock

router = APIRouter(prefix="/api/matches/{match_id}", tags=["predictions"])


def to_out(p: Prediction) -> PredictionOut:
    return PredictionOut(
        id=p.id, game_no=p.game_no, innings=p.innings, over=p.over_no + 1,
        bucket=p.runs_bucket, points=p.points, settled=p.is_settled,
    )


@router.post("/predictions", status_code=201)
def predict(
    match_id: str,
    data: PredictionCreate,
    user: User = Depends(require_fan),
    db: Session = Depends(get_db),
) -> PredictionOut:
    with match_lock:  # no ball can be saved between the check and the commit
        match = db.get(Match, match_id, with_for_update=True)  # row lock on PostgreSQL
        if match is None:
            raise HTTPException(404, "Match not found")
        if data.over > match.overs_limit:
            raise HTTPException(422, "That over is beyond the match limit")
        if data.innings < match.innings or (
            data.innings == match.innings and innings_finished(match, innings_balls(db, match))
        ):
            raise HTTPException(409, "Predictions are locked: that innings is over")
        started = db.scalar(
            select(Ball.id).where(
                Ball.match_id == match_id, Ball.game_no == match.game_no,
                Ball.innings == data.innings, Ball.over_no == data.over - 1,
            ).limit(1)
        )
        if started:
            raise HTTPException(409, "Predictions are locked: that over has started")
        prediction = Prediction(
            user_id=user.id, match_id=match_id, game_no=match.game_no,
            innings=data.innings, over_no=data.over - 1, runs_bucket=data.bucket,
            wicket_guess=False,  # unused column from Phase 2
        )
        db.add(prediction)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "You have already predicted that over")
    return to_out(prediction)


@router.get("/predictions/me")
def my_predictions(
    match: Match = Depends(find_match),
    user: User = Depends(require_fan),
    db: Session = Depends(get_db),
) -> MyPredictions:
    balls = innings_balls(db, match)
    started = max((b.over_no + 1 for b in balls), default=0)
    legal = sum(b.extra_type not in ("wide", "no_ball") for b in balls)
    open_innings, open_over = match.innings, started + 1
    if innings_finished(match, balls) or open_over > match.overs_limit:
        open_innings, open_over = (2, 1) if match.innings == 1 else (None, None)
    mine = db.scalars(
        select(Prediction)
        .where(Prediction.match_id == match.id, Prediction.user_id == user.id)
        .order_by(Prediction.id.desc())
        .limit(20)
    )
    return MyPredictions(
        game_no=match.game_no, innings=match.innings,
        current_over=min(legal // 6 + 1, match.overs_limit),
        open_innings=open_innings, open_over=open_over,
        predictions=[to_out(p) for p in mine],
    )


@router.get("/leaderboard")
def leaderboard(
    match: Match = Depends(find_match), db: Session = Depends(get_db)
) -> Leaderboard:
    total = func.sum(Prediction.points)
    rows = db.execute(
        select(
            User.id, User.username, total, func.count(Prediction.id),
            func.sum(case((Prediction.points == 10, 1), else_=0)),
        )
        .join(Prediction, Prediction.user_id == User.id)
        .where(Prediction.match_id == match.id)
        .group_by(User.id, User.username)
        .order_by(total.desc(), User.username)
    ).all()
    entries, rank, previous = [], 0, None
    for position, (user_id, name, points, count, correct) in enumerate(rows, 1):
        if points != previous:  # equal points share a rank: 1, 1, 3
            rank, previous = position, points
        entries.append(LeaderboardEntry(
            rank=rank, user_id=user_id, username=name, total_points=points,
            predictions=count, correct_predictions=correct,
        ))
    return Leaderboard(match_id=match.id, entries=entries)
