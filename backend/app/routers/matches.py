from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ball import Ball
from app.models.match import Match, MatchInnings
from app.schemas.ball import BallsListResponse
from app.schemas.match import MatchDetailResponse, MatchSummaryResponse
from app.services.scoreboard import (
    ball_to_event,
    build_innings_scoreboard,
    compute_innings_stats_from_balls,
    get_open_prediction_over,
)
from app.services.simulator import simulator_manager

router = APIRouter(prefix="/matches", tags=["Matches"])


def _serialize_match_summary(db: Session, match: Match) -> MatchSummaryResponse:
    latest_seq = (
        db.query(func.max(Ball.seq))
        .filter(Ball.match_id == match.id)
        .scalar()
    ) or 0
    innings_scores = [build_innings_scoreboard(match, inn) for inn in match.innings]
    return MatchSummaryResponse(
        id=match.id,
        title=match.title,
        series_name=match.series_name,
        venue=match.venue,
        format=match.format,
        team_a=match.team_a,
        team_a_short=match.team_a_short,
        team_b=match.team_b,
        team_b_short=match.team_b_short,
        overs_limit=match.overs_limit,
        status=match.status,
        current_innings=match.current_innings,
        toss_info=match.toss_info,
        result_text=match.result_text,
        is_demo=match.is_demo,
        start_time=match.start_time,
        created_at=match.created_at,
        latest_seq=latest_seq,
        innings_scores=innings_scores,
        simulator_running=simulator_manager.is_running(match.id),
    )


@router.get("", response_model=List[MatchSummaryResponse])
def list_matches(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(Match)
    if status_filter:
        q = q.filter(Match.status == status_filter)
    matches = q.order_by(Match.is_demo.desc(), Match.created_at.desc()).all()
    return [_serialize_match_summary(db, m) for m in matches]


@router.get("/{match_id}", response_model=MatchDetailResponse)
def get_match_detail(match_id: str, db: Session = Depends(get_db)):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    summary = _serialize_match_summary(db, match)
    current_inn = next(
        (inn for inn in match.innings if inn.innings_number == match.current_innings),
        match.innings[0] if match.innings else None,
    )
    scoreboard = build_innings_scoreboard(match, current_inn) if current_inn else None

    current_balls = (
        db.query(Ball)
        .filter(Ball.match_id == match.id, Ball.innings == match.current_innings)
        .order_by(Ball.seq.asc())
        .all()
    )
    last_ball_row = (
        db.query(Ball)
        .filter(Ball.match_id == match.id)
        .order_by(Ball.seq.desc())
        .first()
    )
    batting_card, bowling_card, recent_overs = compute_innings_stats_from_balls(
        current_balls,
        striker_name=current_inn.striker_name if current_inn else None,
    )
    open_over, _, _ = get_open_prediction_over(db, match)

    return MatchDetailResponse(
        **summary.model_dump(),
        team_a_players=list(match.team_a_players or []),
        team_b_players=list(match.team_b_players or []),
        scoreboard=scoreboard,
        last_ball=ball_to_event(last_ball_row) if last_ball_row else None,
        recent_overs=recent_overs,
        batting_card=batting_card,
        bowling_card=bowling_card,
        open_prediction_over=open_over,
    )


@router.get("/{match_id}/balls", response_model=BallsListResponse)
def get_match_balls(
    match_id: str,
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    latest_seq = (
        db.query(func.max(Ball.seq))
        .filter(Ball.match_id == match_id)
        .scalar()
    ) or 0

    balls = (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .limit(limit)
        .all()
    )
    return BallsListResponse(
        match_id=match_id,
        since=since,
        latest_seq=latest_seq,
        count=len(balls),
        balls=[ball_to_event(b) for b in balls],
    )
