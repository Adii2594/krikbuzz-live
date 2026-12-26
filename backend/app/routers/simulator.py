from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.match import Match
from app.models.user import User
from app.schemas.ai import SimulatorControlRequest, SimulatorStatusResponse
from app.services.simulator import reset_match_data, simulator_manager
from app.services.ws_manager import ws_hub

router = APIRouter(prefix="/matches/{match_id}/simulate", tags=["Simulator"])


@router.get("", response_model=SimulatorStatusResponse)
def get_simulator_status(
    match_id: str,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        info = simulator_manager.status_dict(db, match_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SimulatorStatusResponse(**info, message="Simulator status retrieved.")


@router.post("", response_model=SimulatorStatusResponse)
async def control_simulator(
    match_id: str,
    payload: Optional[SimulatorControlRequest] = Body(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    req = payload or SimulatorControlRequest(action="start")
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    action = (req.action or "start").lower()

    if action == "start":
        started = await simulator_manager.start(match_id, interval_seconds=req.interval_seconds)
        msg = "Simulator started." if started else "Simulator is already running."
    elif action == "stop":
        stopped = await simulator_manager.stop(match_id)
        msg = "Simulator stopped." if stopped else "Simulator was not running."
    elif action == "reset":
        await simulator_manager.stop(match_id)
        reset_match_data(db, match_id)
        await ws_hub.publish_event(
            match_id,
            {"type": "match_reset", "match_id": match_id},
        )
        msg = "Match reset to ball 0."
    elif action == "step":
        outcome = None
        if req.runs is not None or req.extra_type is not None or (req.wickets or 0) > 0:
            outcome = {
                "runs": req.runs or 0,
                "extras": req.extras or 0,
                "extra_type": req.extra_type,
                "wickets": req.wickets or 0,
                "is_legal": req.is_legal,
                "batter_name": req.batter_name,
                "bowler_name": req.bowler_name,
                "wicket_kind": req.wicket_kind,
            }
        try:
            await simulator_manager.emit_single_delivery(
                db,
                match_id,
                outcome=outcome,
                auto_reset_on_complete=False,
                trigger_ai_commentary=(outcome is None),
            )
            msg = "Single delivery generated and broadcast."
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Allowed actions: start, stop, reset, step.",
        )

    info = simulator_manager.status_dict(db, match_id)
    return SimulatorStatusResponse(**info, message=msg)
