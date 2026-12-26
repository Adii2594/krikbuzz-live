from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Ball, Match
from app.schemas.match import BallExtras, BallList, BallOut, MatchDetail, MatchSummary, Score
from app.simulator.rules import summarise

router = APIRouter(prefix="/api/matches", tags=["matches"])


def find_match(match_id: str, db: Session = Depends(get_db)) -> Match:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(404, "Match not found")
    return match


def summary(match: Match) -> dict:
    return {name: getattr(match, name) for name in MatchSummary.model_fields}


def to_ball(b: Ball) -> BallOut:
    stamp = b.created_at
    return BallOut(
        match_id=b.match_id, game_no=b.game_no, innings=b.innings, seq=b.seq,
        over=b.over_no, ball=b.ball_no, batsman=b.striker, non_striker=b.non_striker,
        bowler=b.bowler, runs=b.runs_bat + b.extra_runs, runs_bat=b.runs_bat,
        extras=BallExtras(type=b.extra_type, runs=b.extra_runs),
        wickets=int(b.is_wicket), wicket_type=b.wicket_type, dismissed=b.dismissed,
        commentary=b.commentary,
        # SQLite drops the time zone; stored times are UTC.
        timestamp=stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc),
    )


@router.get("")
def list_matches(db: Session = Depends(get_db)) -> list[MatchSummary]:
    return [MatchSummary(**summary(m)) for m in db.scalars(select(Match).order_by(Match.id))]


@router.get("/{match_id}")
def match_detail(match: Match = Depends(find_match), db: Session = Depends(get_db)) -> MatchDetail:
    query = select(Ball).where(Ball.match_id == match.id, Ball.game_no == match.game_no)
    balls = list(db.scalars(query.order_by(Ball.seq)))
    scores = [
        Score(
            innings=number,
            batting_team=match.team_a if number == 1 else match.team_b,
            **summarise([b for b in balls if b.innings == number]),
        )
        for number in sorted({b.innings for b in balls})
    ]
    return MatchDetail(
        **summary(match), target=match.target, last_seq=match.last_seq, scores=scores
    )


@router.get("/{match_id}/balls")
def ball_history(
    since: int = Query(0, ge=0),
    limit: int = Query(500, ge=1, le=1000),
    match: Match = Depends(find_match),
    db: Session = Depends(get_db),
) -> BallList:
    query = (
        select(Ball)
        .where(Ball.match_id == match.id, Ball.seq > since)
        .order_by(Ball.seq)
        .limit(limit)
    )
    balls = [to_ball(b) for b in db.scalars(query)]
    return BallList(match_id=match.id, last_seq=match.last_seq, balls=balls)
