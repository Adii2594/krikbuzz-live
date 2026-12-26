from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas import UserOut
from app.schemas.match import SimulatorCommand, SimulatorStatus
from app.simulator.engine import DEMO_ID
from app.simulator.runner import simulator

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


def check_demo(match_id: str) -> None:
    if match_id != DEMO_ID:
        raise HTTPException(404, "Only the demo match has a simulator")


@router.get("/matches/{match_id}/simulator", dependencies=[Depends(check_demo)])
async def simulator_status(match_id: str) -> SimulatorStatus:
    return SimulatorStatus(running=simulator.running)


@router.post("/matches/{match_id}/simulator", dependencies=[Depends(check_demo)])
async def control_simulator(match_id: str, command: SimulatorCommand) -> SimulatorStatus:
    action = simulator.start if command.action == "start" else simulator.stop
    changed = await action()
    return SimulatorStatus(running=simulator.running, changed=changed)
