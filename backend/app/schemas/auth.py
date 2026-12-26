from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    role: Literal["fan", "admin"]
    created_at: datetime


class UserProfileStats(UserResponse):
    total_points: int = 0
    total_predictions: int = 0
    scored_predictions: int = 0
    correct_predictions: int = 0
    matches_participated: int = 0
    accuracy_pct: float = 0.0


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class RoleUpdateRequest(BaseModel):
    role: Literal["fan", "admin"]
