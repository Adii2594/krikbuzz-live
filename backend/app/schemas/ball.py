from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class BallEventSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: Literal["ball"] = "ball"
    id: str
    match_id: str
    seq: int
    innings: int
    over_number: int
    ball_number: int
    runs: int
    extras: int
    extra_type: Optional[str] = None
    wickets: int
    is_legal: bool
    total_ball_runs: int = 0
    batter_name: Optional[str] = None
    non_striker_name: Optional[str] = None
    bowler_name: Optional[str] = None
    wicket_player: Optional[str] = None
    wicket_kind: Optional[str] = None
    commentary: str = ""
    commentary_source: str = "fallback"
    created_at: datetime


class BallsListResponse(BaseModel):
    match_id: str
    since: int
    latest_seq: int
    count: int
    balls: List[BallEventSchema]
