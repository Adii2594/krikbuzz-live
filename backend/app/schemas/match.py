from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class Extras(BaseModel):
    wide: int
    no_ball: int
    bye: int
    leg_bye: int
    total: int


class Score(BaseModel):
    innings: int
    batting_team: str
    runs: int
    wickets: int
    legal_balls: int
    overs: str
    run_rate: float
    extras: Extras


class MatchSummary(BaseModel):
    id: str
    team_a: str
    team_b: str
    status: str
    innings: int
    overs_limit: int
    game_no: int


class MatchDetail(MatchSummary):
    target: int | None
    last_seq: int
    scores: list[Score]


class BallExtras(BaseModel):
    type: str | None
    runs: int


class BallOut(BaseModel):
    match_id: str
    game_no: int
    innings: int
    seq: int
    over: int
    ball: int
    batsman: str
    non_striker: str
    bowler: str
    runs: int
    runs_bat: int
    extras: BallExtras
    wickets: int
    wicket_type: str | None
    dismissed: str | None
    commentary: str
    timestamp: datetime


class BallList(BaseModel):
    match_id: str
    last_seq: int
    balls: list[BallOut]


class SimulatorCommand(BaseModel):
    action: Literal["start", "stop"]


class SimulatorStatus(BaseModel):
    running: bool
    changed: bool = False
