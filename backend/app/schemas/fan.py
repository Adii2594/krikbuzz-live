from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runs_bucket: Literal["0-5", "6-10", "11+"]
    wicket_guess: bool


class ChatCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=200)
