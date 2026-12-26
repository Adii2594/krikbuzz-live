from collections import defaultdict
from typing import Dict, List
from sqlalchemy.orm import Session

from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.leaderboard import LeaderboardEntry, LeaderboardResponse


def build_leaderboard(db: Session, match_id: str, limit: int = 50) -> LeaderboardResponse:
    rows = (
        db.query(Prediction, User.name)
        .join(User, User.id == Prediction.user_id)
        .filter(Prediction.match_id == match_id)
        .order_by(Prediction.created_at.desc())
        .all()
    )

    stats: Dict[str, Dict] = {}
    for pred, user_name in rows:
        entry = stats.setdefault(
            pred.user_id,
            {
                "user_id": pred.user_id,
                "user_name": user_name,
                "total_points": 0,
                "correct_predictions": 0,
                "scored_predictions": 0,
                "total_predictions": 0,
                "recent_points": [],
            },
        )
        entry["total_predictions"] += 1
        if pred.status == "scored" and pred.points is not None:
            entry["scored_predictions"] += 1
            entry["total_points"] += pred.points
            if pred.points == 10:
                entry["correct_predictions"] += 1
            if len(entry["recent_points"]) < 5:
                entry["recent_points"].append(pred.points)

    entries: List[LeaderboardEntry] = []
    for item in stats.values():
        scored = item["scored_predictions"]
        acc = round((item["correct_predictions"] * 100.0) / scored, 1) if scored > 0 else 0.0
        entries.append(
            LeaderboardEntry(
                rank=0,
                user_id=item["user_id"],
                user_name=item["user_name"],
                total_points=item["total_points"],
                correct_predictions=item["correct_predictions"],
                scored_predictions=scored,
                total_predictions=item["total_predictions"],
                accuracy_pct=acc,
                recent_points=item["recent_points"],
            )
        )

    entries.sort(
        key=lambda e: (-e.total_points, -e.correct_predictions, -e.accuracy_pct, e.user_name.lower())
    )
    for idx, entry in enumerate(entries, start=1):
        entry.rank = idx

    return LeaderboardResponse(
        match_id=match_id,
        total_participants=len(entries),
        entries=entries[:limit],
    )
