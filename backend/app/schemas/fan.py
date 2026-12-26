from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictionCreate(BaseModel):
    # Extra fields such as "points" are rejected.
    model_config = ConfigDict(extra="forbid")

    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=1, le=20)
    bucket: Literal["0-5", "6-10", "11+"]


class PredictionOut(BaseModel):
    id: int
    game_no: int
    innings: int
    over: int
    bucket: str
    points: int
    settled: bool


class MyPredictions(BaseModel):
    game_no: int
    innings: int
    current_over: int
    open_innings: int | None
    open_over: int | None
    predictions: list[PredictionOut]


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    username: str
    total_points: int
    predictions: int
    correct_predictions: int


class Leaderboard(BaseModel):
    match_id: str
    entries: list[LeaderboardEntry]


class ChatCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=200)
