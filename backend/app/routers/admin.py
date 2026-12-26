import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.match import Match, MatchInnings
from app.models.user import User
from app.schemas.auth import RoleUpdateRequest, UserResponse
from app.schemas.match import MatchCreateRequest, MatchSummaryResponse, MatchUpdateRequest
from app.routers.matches import _serialize_match_summary
from app.services.ws_manager import ws_hub
from app.services.simulator import simulator_manager

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/overview")
def admin_overview(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    matches = db.query(Match).all()
    users_count = db.query(User).count()
    running_sims = [m.id for m in matches if simulator_manager.is_running(m.id)]
    return {
        "total_matches": len(matches),
        "live_matches": sum(1 for m in matches if m.status == "live"),
        "upcoming_matches": sum(1 for m in matches if m.status == "upcoming"),
        "completed_matches": sum(1 for m in matches if m.status == "completed"),
        "total_users": users_count,
        "active_simulators": running_sims,
        "active_ws_connections": ws_hub.active_connections_count(),
    }


@router.get("/users", response_model=List[UserResponse])
def list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserResponse.model_validate(u) for u in users]


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.id == admin.id and payload.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot revoke your own admin role.",
        )
    user.role = payload.role
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.post("/matches", response_model=MatchSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_match(
    payload: MatchCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    match_id = payload.id or f"m-{uuid.uuid4().hex[:8]}"
    if db.query(Match).filter(Match.id == match_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Match ID '{match_id}' already exists.",
        )

    team_a_players = payload.team_a_players or [f"{payload.team_a_short} Batter {i}" for i in range(1, 12)]
    team_b_players = payload.team_b_players or [f"{payload.team_b_short} Batter {i}" for i in range(1, 12)]

    match = Match(
        id=match_id,
        title=payload.title,
        series_name=payload.series_name,
        venue=payload.venue,
        format=payload.format,
        team_a=payload.team_a,
        team_a_short=payload.team_a_short.upper(),
        team_b=payload.team_b,
        team_b_short=payload.team_b_short.upper(),
        overs_limit=payload.overs_limit,
        status=payload.status,
        current_innings=1,
        toss_info=payload.toss_info,
        team_a_players=team_a_players,
        team_b_players=team_b_players,
    )
    db.add(match)
    db.flush()

    db.add(
        MatchInnings(
            match_id=match.id,
            innings_number=1,
            batting_team=match.team_a,
            bowling_team=match.team_b,
            status="in_progress" if match.status == "live" else "not_started",
            striker_name=team_a_players[0],
            non_striker_name=team_a_players[1],
            current_bowler=team_b_players[-1],
        )
    )
    db.add(
        MatchInnings(
            match_id=match.id,
            innings_number=2,
            batting_team=match.team_b,
            bowling_team=match.team_a,
            status="not_started",
            striker_name=team_b_players[0],
            non_striker_name=team_b_players[1],
            current_bowler=team_a_players[-1],
        )
    )
    db.commit()
    db.refresh(match)
    return _serialize_match_summary(db, match)


@router.patch("/matches/{match_id}", response_model=MatchSummaryResponse)
def update_match(
    match_id: str,
    payload: MatchUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    for field_name in ("title", "venue", "status", "toss_info", "result_text"):
        val = getattr(payload, field_name)
        if val is not None:
            setattr(match, field_name, val)
    db.commit()
    db.refresh(match)
    return _serialize_match_summary(db, match)
