from typing import List, Optional
from pydantic import BaseModel


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: str
    user_name: str
    total_points: int
    correct_predictions: int
    scored_predictions: int
    total_predictions: int
    accuracy_pct: float
    recent_points: List[int]


class LeaderboardResponse(BaseModel):
    match_id: str
    total_participants: int
    entries: List[LeaderboardEntry]
