from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ball import BallEventSchema


class BatterStat(BaseModel):
    name: str
    runs: int
    balls: int
    fours: int
    sixes: int
    strike_rate: float
    is_out: bool = False
    is_striker: bool = False


class BowlerStat(BaseModel):
    name: str
    legal_balls: int
    overs_display: str
    runs_conceded: int
    wickets: int
    economy: float


class OverSummary(BaseModel):
    innings: int
    over_number: int
    runs: int
    wickets: int
    balls: List[str]


class InningsScoreboard(BaseModel):
    innings_number: int
    batting_team: str
    bowling_team: str
    total_runs: int
    total_wickets: int
    legal_balls: int
    completed_overs: int
    balls_in_over: int
    overs_display: str
    run_rate: float
    required_run_rate: Optional[float] = None
    target: Optional[int] = None
    runs_needed: Optional[int] = None
    balls_remaining: Optional[int] = None
    extras_total: int = 0
    status: str
    striker_name: Optional[str] = None
    non_striker_name: Optional[str] = None
    current_bowler: Optional[str] = None
    partnership_runs: int = 0
    partnership_balls: int = 0


class MatchSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    series_name: Optional[str] = None
    venue: Optional[str] = None
    format: str
    team_a: str
    team_a_short: str
    team_b: str
    team_b_short: str
    overs_limit: int
    status: str
    current_innings: int
    toss_info: Optional[str] = None
    result_text: Optional[str] = None
    is_demo: bool
    start_time: Optional[datetime] = None
    created_at: datetime
    latest_seq: int = 0
    innings_scores: List[InningsScoreboard] = Field(default_factory=list)
    simulator_running: bool = False


class MatchDetailResponse(MatchSummaryResponse):
    team_a_players: List[str] = Field(default_factory=list)
    team_b_players: List[str] = Field(default_factory=list)
    scoreboard: Optional[InningsScoreboard] = None
    last_ball: Optional[BallEventSchema] = None
    recent_overs: List[OverSummary] = Field(default_factory=list)
    batting_card: List[BatterStat] = Field(default_factory=list)
    bowling_card: List[BowlerStat] = Field(default_factory=list)
    open_prediction_over: Optional[int] = None


class MatchCreateRequest(BaseModel):
    id: Optional[str] = Field(default=None, min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    title: str = Field(..., min_length=3, max_length=200)
    series_name: Optional[str] = None
    venue: Optional[str] = None
    format: str = "T20"
    team_a: str = Field(..., min_length=2, max_length=100)
    team_a_short: str = Field(..., min_length=2, max_length=10)
    team_b: str = Field(..., min_length=2, max_length=100)
    team_b_short: str = Field(..., min_length=2, max_length=10)
    overs_limit: int = Field(default=20, ge=1, le=50)
    status: Literal["upcoming", "live", "innings_break", "completed"] = "upcoming"
    toss_info: Optional[str] = None
    team_a_players: List[str] = Field(default_factory=list)
    team_b_players: List[str] = Field(default_factory=list)


class MatchUpdateRequest(BaseModel):
    title: Optional[str] = None
    venue: Optional[str] = None
    status: Optional[Literal["upcoming", "live", "innings_break", "completed"]] = None
    toss_info: Optional[str] = None
    result_text: Optional[str] = None
