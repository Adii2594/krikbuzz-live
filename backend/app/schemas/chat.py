from datetime import datetime
from typing import List
from pydantic import BaseModel, Field


class ChatCreateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)


class ChatMessageResponse(BaseModel):
    id: str
    match_id: str
    user_id: str
    user_name: str
    user_role: str
    text: str
    created_at: datetime


class ChatListResponse(BaseModel):
    match_id: str
    count: int
    messages: List[ChatMessageResponse]
