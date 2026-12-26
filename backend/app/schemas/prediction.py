from datetime import datetime
from typing import List, Literal, Optional
from pydantic import AliasChoices, BaseModel, ConfigDict, Field


PredictionBucket = Literal["0-5", "6-10", "11+"]


class PredictionCreateRequest(BaseModel):
    innings: int
    # The assignment body uses "over"; the frontend sends "over_number".
    over_number: int = Field(validation_alias=AliasChoices("over", "over_number"))
    bucket: PredictionBucket


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    match_id: str
    innings: int
    over_number: int
    bucket: str
    actual_runs: Optional[int] = None
    actual_bucket: Optional[str] = None
    points: Optional[int] = None
    status: str
    created_at: datetime
    scored_at: Optional[datetime] = None


class PredictionsStateResponse(BaseModel):
    match_id: str
    current_innings: int
    open_over_number: Optional[int] = None
    is_open: bool
    lock_reason: Optional[str] = None
    total_points: int = 0
    predictions: List[PredictionResponse]
