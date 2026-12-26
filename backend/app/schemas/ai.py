from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AskMatchRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


class AskMatchResponse(BaseModel):
    match_id: str
    question: str
    answer: str
    source: str  # ai | grounded_fallback
    facts_used: Dict[str, Any] = Field(default_factory=dict)


class SimulatorControlRequest(BaseModel):
    action: str = Field(default="start", description="start | stop | reset | step")
    interval_seconds: Optional[float] = Field(default=None, ge=0.1, le=30.0)
    # Deterministic test delivery fields when action == "step"
    runs: Optional[int] = Field(default=None, ge=0, le=6)
    extras: Optional[int] = Field(default=0, ge=0, le=5)
    extra_type: Optional[str] = None
    wickets: Optional[int] = Field(default=0, ge=0, le=1)
    is_legal: Optional[bool] = None
    batter_name: Optional[str] = None
    bowler_name: Optional[str] = None
    wicket_kind: Optional[str] = None


class SimulatorStatusResponse(BaseModel):
    match_id: str
    running: bool
    interval_seconds: float
    match_status: str
    latest_seq: int
    current_innings: int
    overs_display: str
    score_display: str
    balls_generated_this_run: int = 0
    message: str
