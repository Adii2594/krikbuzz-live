from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.match import Match
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.prediction import (
    PredictionCreateRequest,
    PredictionResponse,
    PredictionsStateResponse,
)
from app.services.predictions import has_over_started
from app.services.scoreboard import get_open_prediction_over

router = APIRouter(prefix="/matches/{match_id}/predictions", tags=["Predictions"])


@router.post("", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def submit_prediction(
    match_id: str,
    payload: PredictionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    if match.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Predictions are closed because this match is completed.",
        )
    if payload.innings not in (1, 2):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Innings must be 1 or 2.")
    if payload.over_number < 1 or payload.over_number > match.overs_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Over number must be between 1 and {match.overs_limit}.",
        )
    if payload.innings < match.current_innings:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This innings has already concluded; predictions are locked.",
        )
    if has_over_started(db, match_id, payload.innings, payload.over_number):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Over {payload.over_number} (innings {payload.innings}) has already begun. Predictions are locked.",
        )

    existing = (
        db.query(Prediction)
        .filter(
            Prediction.user_id == current_user.id,
            Prediction.match_id == match_id,
            Prediction.innings == payload.innings,
            Prediction.over_number == payload.over_number,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"You have already submitted a prediction for innings {payload.innings}, over {payload.over_number}.",
        )

    pred = Prediction(
        user_id=current_user.id,
        match_id=match_id,
        innings=payload.innings,
        over_number=payload.over_number,
        bucket=payload.bucket,
        status="pending",
    )
    try:
        db.add(pred)
        db.commit()
        db.refresh(pred)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate prediction is not allowed for the same innings and over.",
        )

    return PredictionResponse.model_validate(pred)


@router.get("", response_model=PredictionsStateResponse)
def list_predictions(
    match_id: str,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    open_over, is_open, lock_reason = get_open_prediction_over(db, match)
    preds = []
    total_points = 0
    if current_user is not None:
        rows = (
            db.query(Prediction)
            .filter(Prediction.match_id == match_id, Prediction.user_id == current_user.id)
            .order_by(Prediction.innings.desc(), Prediction.over_number.desc())
            .all()
        )
        preds = [PredictionResponse.model_validate(r) for r in rows]
        total_points = sum(r.points or 0 for r in rows if r.status == "scored")

    return PredictionsStateResponse(
        match_id=match_id,
        current_innings=match.current_innings,
        open_over_number=open_over,
        is_open=is_open,
        lock_reason=lock_reason,
        total_points=total_points,
        predictions=preds,
    )
