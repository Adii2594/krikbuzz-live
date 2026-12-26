from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.match import Match
from app.schemas.ai import AskMatchRequest, AskMatchResponse
from app.services.ask_match import answer_match_question

router = APIRouter(prefix="/matches/{match_id}/ask", tags=["AI Match Q&A"])


@router.post("", response_model=AskMatchResponse)
async def ask_the_match(
    match_id: str,
    payload: AskMatchRequest,
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    question = payload.question.strip()
    if len(question) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid question.",
        )

    answer, source, facts = await answer_match_question(db, match, question)
    return AskMatchResponse(
        match_id=match_id,
        question=question,
        answer=answer,
        source=source,
        facts_used={
            "status": facts["status"],
            "current_innings": facts["current_innings"],
            "total_deliveries_recorded": facts["total_deliveries_recorded"],
            "top_scorer": facts["top_scorer"],
            "top_bowler": facts["top_bowler"],
            "current_innings_summary": (
                {
                    "batting_team": facts["current_innings_summary"]["batting_team"],
                    "score": facts["current_innings_summary"]["score"],
                    "overs": facts["current_innings_summary"]["overs"],
                    "run_rate": facts["current_innings_summary"]["run_rate"],
                    "striker": facts["current_innings_summary"]["striker"],
                    "non_striker": facts["current_innings_summary"]["non_striker"],
                    "current_bowler": facts["current_innings_summary"]["current_bowler"],
                }
                if facts.get("current_innings_summary")
                else None
            ),
        },
    )
