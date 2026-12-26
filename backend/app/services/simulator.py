import asyncio
import logging
import random
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.ball import Ball
from app.models.match import Match, MatchInnings
from app.models.prediction import OverScore, Prediction
from app.services.ai_service import build_fallback_commentary, generate_ball_commentary
from app.services.leaderboard import build_leaderboard
from app.services.predictions import score_completed_over
from app.services.scoreboard import ball_to_event, build_innings_scoreboard, format_overs
from app.services.ws_manager import ws_hub

logger = logging.getLogger(__name__)

# Realistic T20 delivery probability distribution
_DELIVERY_OUTCOMES = [
    {"runs": 0, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 28},
    {"runs": 1, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 30},
    {"runs": 2, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 11},
    {"runs": 3, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 2},
    {"runs": 4, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 11},
    {"runs": 6, "extras": 0, "extra_type": None, "wickets": 0, "is_legal": True, "weight": 6},
    {"runs": 0, "extras": 1, "extra_type": "wide", "wickets": 0, "is_legal": False, "weight": 4},
    {"runs": 0, "extras": 1, "extra_type": "no_ball", "wickets": 0, "is_legal": False, "weight": 2},
    {"runs": 0, "extras": 1, "extra_type": "leg_bye", "wickets": 0, "is_legal": True, "weight": 2},
    {"runs": 0, "extras": 0, "extra_type": None, "wickets": 1, "is_legal": True, "weight": 4},
]

_WICKET_KINDS = ["caught", "bowled", "lbw", "caught behind", "run out"]


def _choose_random_outcome() -> Dict[str, Any]:
    weights = [o["weight"] for o in _DELIVERY_OUTCOMES]
    chosen = dict(random.choices(_DELIVERY_OUTCOMES, weights=weights, k=1)[0])
    chosen.pop("weight", None)
    if chosen["extra_type"] == "no_ball" and random.random() < 0.4:
        chosen["runs"] = random.choice([1, 4, 6])
    if chosen["wickets"] > 0:
        chosen["wicket_kind"] = random.choice(_WICKET_KINDS)
    return chosen


def _ensure_players(players: list, fallback_prefix: str) -> list[str]:
    if players and len(players) >= 11:
        return players
    defaults = list(players or [])
    while len(defaults) < 11:
        defaults.append(f"{fallback_prefix} Player {len(defaults) + 1}")
    return defaults


def _pick_next_batter(squad: list[str], out_players: set[str], on_crease: set[str]) -> str:
    for p in squad:
        if p not in out_players and p not in on_crease:
            return p
    return f"Tailender {len(out_players) + 1}"


def reset_match_data(db: Session, match_id: str) -> Match:
    """Resets balls, innings totals, predictions, and over scores for a fresh demo match loop."""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise ValueError(f"Match '{match_id}' not found.")

    highest = db.query(func.max(Ball.seq)).filter(Ball.match_id == match_id).scalar()
    match.last_seq = max(match.last_seq or 0, highest or 0)
    db.query(Ball).filter(Ball.match_id == match_id).delete(synchronize_session=False)
    db.query(OverScore).filter(OverScore.match_id == match_id).delete(synchronize_session=False)
    db.query(Prediction).filter(Prediction.match_id == match_id).delete(synchronize_session=False)

    team_a_squad = _ensure_players(match.team_a_players, match.team_a_short)
    team_b_squad = _ensure_players(match.team_b_players, match.team_b_short)

    for inn in match.innings:
        is_first = inn.innings_number == 1
        batting_squad = team_a_squad if is_first else team_b_squad
        bowling_squad = team_b_squad if is_first else team_a_squad
        inn.batting_team = match.team_a if is_first else match.team_b
        inn.bowling_team = match.team_b if is_first else match.team_a
        inn.total_runs = 0
        inn.total_wickets = 0
        inn.legal_balls = 0
        inn.extras_total = 0
        inn.target = None
        inn.status = "in_progress" if is_first else "not_started"
        inn.striker_name = batting_squad[0]
        inn.non_striker_name = batting_squad[1]
        inn.current_bowler = bowling_squad[-1]
        inn.partnership_runs = 0
        inn.partnership_balls = 0

    match.status = "live"
    match.current_innings = 1
    match.result_text = None
    match.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(match)
    return match


def record_delivery_sync(
    db: Session,
    match_id: str,
    outcome: Optional[Dict[str, Any]] = None,
    auto_reset_on_complete: bool = False,
) -> Dict[str, Any]:
    """
    Atomically persists one delivery with a unique monotonically increasing `seq`,
    updates innings scoreboard, scores completed overs idempotently, and handles
    innings transitions / match completion.
    """
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise ValueError(f"Match '{match_id}' not found.")

    if match.status == "completed":
        if auto_reset_on_complete:
            match = reset_match_data(db, match_id)
        else:
            raise RuntimeError("Match is already completed.")

    if match.status in ("upcoming", "innings_break"):
        match.status = "live"

    inn = (
        db.query(MatchInnings)
        .filter(
            MatchInnings.match_id == match.id,
            MatchInnings.innings_number == match.current_innings,
        )
        .first()
    )
    if not inn:
        raise ValueError(f"Innings {match.current_innings} not initialized for match '{match_id}'.")

    if inn.status != "in_progress":
        inn.status = "in_progress"

    team_a_squad = _ensure_players(match.team_a_players, match.team_a_short)
    team_b_squad = _ensure_players(match.team_b_players, match.team_b_short)
    batting_squad = team_a_squad if inn.batting_team == match.team_a else team_b_squad
    bowling_squad = team_b_squad if inn.batting_team == match.team_a else team_a_squad

    if not inn.striker_name:
        inn.striker_name = batting_squad[0]
    if not inn.non_striker_name:
        inn.non_striker_name = batting_squad[1]
    if not inn.current_bowler:
        inn.current_bowler = bowling_squad[-1]

    ev = dict(outcome) if outcome is not None else _choose_random_outcome()
    runs = int(ev.get("runs", 0) or 0)
    extras = int(ev.get("extras", 0) or 0)
    extra_type = ev.get("extra_type")
    wickets = int(ev.get("wickets", 0) or 0)
    if ev.get("is_legal") is not None:
        is_legal = bool(ev["is_legal"])
    else:
        is_legal = extra_type not in ("wide", "no_ball")

    batter_name = ev.get("batter_name") or inn.striker_name
    bowler_name = ev.get("bowler_name") or inn.current_bowler
    non_striker_name = inn.non_striker_name
    wicket_kind = ev.get("wicket_kind") if wickets > 0 else None
    wicket_player = batter_name if wickets > 0 else None

    # Calculate over_number (1-indexed) and ball_number (1..6)
    over_number = (inn.legal_balls // 6) + 1
    if is_legal:
        ball_number = (inn.legal_balls % 6) + 1
    else:
        ball_number = min(6, (inn.legal_balls % 6) + 1)

    ball_ctx = {
        "match_id": match.id,
        "innings": inn.innings_number,
        "over_number": over_number,
        "ball_number": ball_number,
        "runs": runs,
        "extras": extras,
        "extra_type": extra_type,
        "wickets": wickets,
        "is_legal": is_legal,
        "batter_name": batter_name,
        "bowler_name": bowler_name,
        "wicket_kind": wicket_kind,
    }
    fallback_commentary = build_fallback_commentary(ball_ctx)

    # Persist with monotonically increasing seq, retrying on rare race conflicts
    ball: Optional[Ball] = None
    for attempt in range(5):
        max_seq = (
            db.query(func.max(Ball.seq))
            .filter(Ball.match_id == match.id)
            .scalar()
        )
        next_seq = max(max_seq or 0, match.last_seq or 0) + 1
        ball = Ball(
            match_id=match.id,
            seq=next_seq,
            innings=inn.innings_number,
            over_number=over_number,
            ball_number=ball_number,
            runs=runs,
            extras=extras,
            extra_type=extra_type,
            wickets=wickets,
            is_legal=is_legal,
            batter_name=batter_name,
            non_striker_name=non_striker_name,
            bowler_name=bowler_name,
            wicket_player=wicket_player,
            wicket_kind=wicket_kind,
            commentary=fallback_commentary,
            commentary_source="fallback",
            created_at=datetime.now(timezone.utc),
        )
        try:
            with db.begin_nested():
                db.add(ball)
                db.flush()
            break
        except IntegrityError:
            if attempt == 4:
                raise
            ball = None

    assert ball is not None

    # Update innings scoreboard
    inn.total_runs += runs + extras
    inn.total_wickets += wickets
    inn.extras_total += extras
    if is_legal:
        inn.legal_balls += 1
        inn.partnership_balls += 1

    # Strike rotation and wickets
    if wickets > 0:
        out_rows = (
            db.query(Ball.wicket_player)
            .filter(
                Ball.match_id == match.id,
                Ball.innings == inn.innings_number,
                Ball.wickets > 0,
            )
            .all()
        )
        out_players = {r[0] for r in out_rows if r[0]}
        inn.partnership_runs = 0
        inn.partnership_balls = 0
        if inn.total_wickets < 10:
            next_bat = _pick_next_batter(
                batting_squad,
                out_players,
                {p for p in [inn.striker_name, inn.non_striker_name] if p and p != wicket_player},
            )
            inn.striker_name = next_bat
    else:
        inn.partnership_runs += runs + extras
        # Odd bat runs or odd byes/leg-byes rotate strike
        swap_runs = runs if extra_type not in ("bye", "leg_bye") else extras
        if swap_runs % 2 == 1:
            inn.striker_name, inn.non_striker_name = inn.non_striker_name, inn.striker_name

    over_completed = is_legal and (inn.legal_balls % 6 == 0)
    if over_completed:
        # Rotate strike & switch bowler at end of over
        inn.striker_name, inn.non_striker_name = inn.non_striker_name, inn.striker_name
        bowler_pool = bowling_squad[-5:] if len(bowling_squad) >= 5 else bowling_squad
        completed_over_idx = inn.legal_balls // 6
        inn.current_bowler = bowler_pool[completed_over_idx % len(bowler_pool)]

    # Check innings / match completion
    max_legal_balls = match.overs_limit * 6
    target_chased = (
        inn.innings_number == 2 and inn.target is not None and inn.total_runs >= inn.target
    )
    all_out = inn.total_wickets >= 10
    overs_done = inn.legal_balls >= max_legal_balls

    innings_ended = target_chased or all_out or overs_done
    match_completed = False

    if innings_ended:
        inn.status = "completed"
        if inn.innings_number == 1:
            inn2 = (
                db.query(MatchInnings)
                .filter(MatchInnings.match_id == match.id, MatchInnings.innings_number == 2)
                .first()
            )
            if inn2:
                inn2.target = inn.total_runs + 1
                inn2.status = "in_progress"
                inn2.striker_name = team_b_squad[0]
                inn2.non_striker_name = team_b_squad[1]
                inn2.current_bowler = team_a_squad[-1]
                match.current_innings = 2
                match.status = "live"
            else:
                match.status = "completed"
                match_completed = True
        else:
            match.status = "completed"
            match_completed = True
            if target_chased:
                wkts_left = max(0, 10 - inn.total_wickets)
                match.result_text = f"{inn.batting_team} won by {wkts_left} wicket{'s' if wkts_left != 1 else ''}"
            else:
                inn1 = (
                    db.query(MatchInnings)
                    .filter(MatchInnings.match_id == match.id, MatchInnings.innings_number == 1)
                    .first()
                )
                if inn1 and inn1.total_runs == inn.total_runs:
                    match.result_text = "Match tied!"
                elif inn1:
                    margin = inn1.total_runs - inn.total_runs
                    match.result_text = f"{inn1.batting_team} won by {margin} run{'s' if margin != 1 else ''}"

    match.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ball)
    db.refresh(inn)
    db.refresh(match)

    # Idempotently score predictions when an over completes OR innings finishes mid-over
    over_scored_result = None
    if over_completed or innings_ended:
        over_scored_result = score_completed_over(db, match.id, inn.innings_number, over_number)

    scoreboard = build_innings_scoreboard(match, inn)
    ball_event = ball_to_event(ball).model_dump(mode="json")

    return {
        "ball_event": ball_event,
        "ball_context": ball_ctx,
        "scoreboard": scoreboard.model_dump(mode="json"),
        "match_status": match.status,
        "current_innings": match.current_innings,
        "over_completed": over_completed,
        "innings_ended": innings_ended,
        "match_completed": match_completed,
        "over_scored": over_scored_result,
    }


async def _enhance_commentary_async(match_id: str, seq: int, ball_ctx: Dict[str, Any]) -> None:
    """
    Generates AI commentary asynchronously AFTER the ball event is already persisted and broadcast.
    Never blocks ball storage, scoreboard updates, or WebSocket latency.
    """
    text, source = await generate_ball_commentary(ball_ctx)
    if source != "ai" or not text:
        return
    db = SessionLocal()
    try:
        ball = (
            db.query(Ball)
            .filter(Ball.match_id == match_id, Ball.seq == seq)
            .first()
        )
        if ball:
            ball.commentary = text
            ball.commentary_source = "ai"
            db.commit()
            await ws_hub.publish_event(
                match_id,
                {
                    "type": "commentary_update",
                    "match_id": match_id,
                    "seq": seq,
                    "commentary": text,
                    "commentary_source": "ai",
                },
            )
    except Exception as exc:
        logger.warning("Async commentary update failed for %s seq %s: %s", match_id, seq, exc)
    finally:
        db.close()


class MatchSimulatorManager:
    """Manages continuous background simulator tasks, ensuring no duplicate loops per match."""

    def __init__(self):
        self._tasks: Dict[str, asyncio.Task] = {}
        self._intervals: Dict[str, float] = {}
        self._counts: Dict[str, int] = {}
        self._lock = asyncio.Lock()
        self._session_factory: Callable[[], Session] = SessionLocal

    def set_session_factory(self, factory: Callable[[], Session]) -> None:
        self._session_factory = factory

    def is_running(self, match_id: str) -> bool:
        task = self._tasks.get(match_id)
        return task is not None and not task.done()

    def get_interval(self, match_id: str) -> float:
        return self._intervals.get(match_id, settings.SIMULATOR_INTERVAL_SECONDS)

    def get_balls_generated(self, match_id: str) -> int:
        return self._counts.get(match_id, 0)

    def status_dict(self, db: Session, match_id: str) -> Dict[str, Any]:
        match = db.query(Match).filter(Match.id == match_id).first()
        if not match:
            raise ValueError(f"Match '{match_id}' not found.")
        max_seq = (
            db.query(func.max(Ball.seq))
            .filter(Ball.match_id == match_id)
            .scalar()
        ) or 0
        inn = (
            db.query(MatchInnings)
            .filter(MatchInnings.match_id == match_id, MatchInnings.innings_number == match.current_innings)
            .first()
        )
        score_display = f"{inn.total_runs}/{inn.total_wickets}" if inn else "0/0"
        overs_display = format_overs(inn.legal_balls) if inn else "0.0"
        return {
            "match_id": match_id,
            "running": self.is_running(match_id),
            "interval_seconds": self.get_interval(match_id),
            "match_status": match.status,
            "latest_seq": max_seq,
            "current_innings": match.current_innings,
            "overs_display": overs_display,
            "score_display": score_display,
            "balls_generated_this_run": self.get_balls_generated(match_id),
        }

    async def start(self, match_id: str, interval_seconds: Optional[float] = None) -> bool:
        async with self._lock:
            if interval_seconds is not None:
                self._intervals[match_id] = max(0.1, float(interval_seconds))
            if self.is_running(match_id):
                return False
            self._counts[match_id] = 0
            task = asyncio.create_task(
                self._run_loop(match_id),
                name=f"krikbuzz-sim-{match_id}",
            )
            self._tasks[match_id] = task
            logger.info("Started simulator for match '%s' (interval=%.2fs)", match_id, self.get_interval(match_id))
            return True

    async def stop(self, match_id: str) -> bool:
        async with self._lock:
            task = self._tasks.pop(match_id, None)
            if not task or task.done():
                return False
            task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        logger.info("Stopped simulator for match '%s'", match_id)
        return True

    async def emit_single_delivery(
        self,
        db: Session,
        match_id: str,
        outcome: Optional[Dict[str, Any]] = None,
        auto_reset_on_complete: bool = False,
        trigger_ai_commentary: bool = True,
    ) -> Dict[str, Any]:
        result = record_delivery_sync(
            db,
            match_id,
            outcome=outcome,
            auto_reset_on_complete=auto_reset_on_complete,
        )
        self._counts[match_id] = self._counts.get(match_id, 0) + 1

        # 1. Publish ball event immediately via Redis Pub/Sub (sub-second latency!)
        await ws_hub.publish_event(match_id, result["ball_event"])

        # 2. Publish scoreboard snapshot event
        await ws_hub.publish_event(
            match_id,
            {
                "type": "scoreboard",
                "match_id": match_id,
                "match_status": result["match_status"],
                "current_innings": result["current_innings"],
                "scoreboard": result["scoreboard"],
                "seq": result["ball_event"]["seq"],
            },
        )

        # 3. Publish prediction / leaderboard updates if an over was scored
        if result["over_scored"] is not None:
            lb = build_leaderboard(db, match_id)
            await ws_hub.publish_event(
                match_id,
                {
                    "type": "leaderboard_update",
                    "match_id": match_id,
                    "over_scored": result["over_scored"],
                    "leaderboard": lb.model_dump(mode="json"),
                },
            )

        # 4. Enhance commentary asynchronously without blocking live broadcasting
        if trigger_ai_commentary:
            asyncio.create_task(
                _enhance_commentary_async(
                    match_id,
                    result["ball_event"]["seq"],
                    result["ball_context"],
                )
            )
        return result

    async def _run_loop(self, match_id: str) -> None:
        try:
            while True:
                interval = self.get_interval(match_id)
                db = self._session_factory()
                try:
                    match = db.query(Match).filter(Match.id == match_id).first()
                    if not match:
                        logger.warning("Simulator stopping: match '%s' no longer exists", match_id)
                        break
                    result = await self.emit_single_delivery(
                        db,
                        match_id,
                        auto_reset_on_complete=bool(match.is_demo),
                        trigger_ai_commentary=True,
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.exception("Simulator error for match '%s': %s", match_id, exc)
                finally:
                    db.close()

                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            pass

    async def stop_all(self) -> None:
        async with self._lock:
            tasks = list(self._tasks.values())
            self._tasks.clear()
        for t in tasks:
            t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


simulator_manager = MatchSimulatorManager()
