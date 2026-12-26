from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    SignupRequest,
    UserProfileStats,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        role="fan",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role, extra_claims={"name": user.name})
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(subject=user.id, role=user.role, extra_claims={"name": user.name})
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserProfileStats)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    preds = db.query(Prediction).filter(Prediction.user_id == current_user.id).all()
    total_predictions = len(preds)
    scored = [p for p in preds if p.status == "scored" and p.points is not None]
    scored_predictions = len(scored)
    total_points = sum(p.points or 0 for p in scored)
    correct_predictions = sum(1 for p in scored if p.points == 10)
    matches_participated = len({p.match_id for p in preds})
    accuracy_pct = round((correct_predictions * 100.0) / scored_predictions, 1) if scored_predictions else 0.0

    return UserProfileStats(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
        total_points=total_points,
        total_predictions=total_predictions,
        scored_predictions=scored_predictions,
        correct_predictions=correct_predictions,
        matches_participated=matches_participated,
        accuracy_pct=accuracy_pct,
    )
