from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rate_limit import auth_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas import LoginRequest, SignupRequest, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Checked when the email is unknown, so both failures take about the same time.
DUMMY_HASH = hash_password("not-a-real-password")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def token_for(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        user=UserOut.model_validate(user),
    )


@router.post("/signup", status_code=201, dependencies=[Depends(auth_limit)])
def signup(data: SignupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = data.email.lower()
    taken = db.scalar(
        select(User).where(
            or_(User.email == email, func.lower(User.username) == data.username.lower())
        )
    )
    if taken:
        raise HTTPException(409, "Email or username is already registered")
    user = User(
        username=data.username,
        email=email,
        password_hash=hash_password(data.password.get_secret_value()),
        role=UserRole.FAN,
    )
    db.add(user)
    db.commit()
    return token_for(user)


@router.post("/login", dependencies=[Depends(auth_limit)])
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    stored = user.password_hash if user else DUMMY_HASH
    if not verify_password(data.password.get_secret_value(), stored) or not user:
        raise HTTPException(401, "Wrong email or password")
    return token_for(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
