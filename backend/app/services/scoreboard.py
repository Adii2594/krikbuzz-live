from collections import defaultdict
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.ball import Ball
from app.models.match import Match, MatchInnings
from app.schemas.ball import BallEventSchema
from app.schemas.match import (
    BatterStat,
    BowlerStat,
    InningsScoreboard,
    OverSummary,
)


def format_overs(legal_balls: int) -> str:
    completed = legal_balls // 6
    rem = legal_balls % 6
    return f"{completed}.{rem}"


def calculate_run_rate(total_runs: int, legal_balls: int) -> float:
    if legal_balls <= 0:
        return 0.0
    return round((total_runs * 6.0) / legal_balls, 2)


def calculate_required_run_rate(
    target: Optional[int], total_runs: int, legal_balls: int, overs_limit: int
) -> Tuple[Optional[float], Optional[int], Optional[int]]:
    if target is None:
        return None, None, None
    runs_needed = max(0, target - total_runs)
    total_balls = overs_limit * 6
    balls_remaining = max(0, total_balls - legal_balls)
    if runs_needed == 0:
        return 0.0, 0, balls_remaining
    if balls_remaining <= 0:
        return None, runs_needed, 0
    rrr = round((runs_needed * 6.0) / balls_remaining, 2)
    return rrr, runs_needed, balls_remaining


def ball_to_event(ball: Ball) -> BallEventSchema:
    return BallEventSchema(
        type="ball",
        id=ball.id,
        match_id=ball.match_id,
        seq=ball.seq,
        innings=ball.innings,
        over_number=ball.over_number,
        ball_number=ball.ball_number,
        runs=ball.runs,
        extras=ball.extras,
        extra_type=ball.extra_type,
        wickets=ball.wickets,
        is_legal=ball.is_legal,
        total_ball_runs=ball.runs + ball.extras,
        batter_name=ball.batter_name,
        non_striker_name=ball.non_striker_name,
        bowler_name=ball.bowler_name,
        wicket_player=ball.wicket_player,
        wicket_kind=ball.wicket_kind,
        commentary=ball.commentary or "",
        commentary_source=ball.commentary_source or "fallback",
        created_at=ball.created_at,
    )


def ball_badge(ball: Ball) -> str:
    if ball.wickets > 0:
        if ball.runs > 0:
            return f"{ball.runs}+W"
        return "W"
    if ball.extra_type == "wide":
        return "WD" if ball.extras <= 1 else f"{ball.extras}WD"
    if ball.extra_type == "no_ball":
        if ball.runs > 0:
            return f"{ball.runs}+NB"
        return "NB"
    if ball.extra_type == "bye":
        return f"{ball.extras}B"
    if ball.extra_type == "leg_bye":
        return f"{ball.extras}LB"
    return str(ball.runs)


def build_innings_scoreboard(match: Match, inn: MatchInnings) -> InningsScoreboard:
    completed_overs = inn.legal_balls // 6
    balls_in_over = inn.legal_balls % 6
    rr = calculate_run_rate(inn.total_runs, inn.legal_balls)
    rrr, runs_needed, balls_remaining = calculate_required_run_rate(
        inn.target, inn.total_runs, inn.legal_balls, match.overs_limit
    )
    return InningsScoreboard(
        innings_number=inn.innings_number,
        batting_team=inn.batting_team,
        bowling_team=inn.bowling_team,
        total_runs=inn.total_runs,
        total_wickets=inn.total_wickets,
        legal_balls=inn.legal_balls,
        completed_overs=completed_overs,
        balls_in_over=balls_in_over,
        overs_display=format_overs(inn.legal_balls),
        run_rate=rr,
        required_run_rate=rrr,
        target=inn.target,
        runs_needed=runs_needed,
        balls_remaining=balls_remaining,
        extras_total=inn.extras_total,
        status=inn.status,
        striker_name=inn.striker_name,
        non_striker_name=inn.non_striker_name,
        current_bowler=inn.current_bowler,
        partnership_runs=inn.partnership_runs,
        partnership_balls=inn.partnership_balls,
    )


def compute_innings_stats_from_balls(
    balls: List[Ball],
    striker_name: Optional[str] = None,
) -> Tuple[List[BatterStat], List[BowlerStat], List[OverSummary]]:
    batters: Dict[str, Dict] = {}
    bowlers: Dict[str, Dict] = {}
    overs_map: Dict[Tuple[int, int], Dict] = {}

    for b in balls:
        # Batting stats
        if b.batter_name:
            entry = batters.setdefault(
                b.batter_name,
                {"name": b.batter_name, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "is_out": False},
            )
            # In cricket, wides do not count as a ball faced; batter runs only on non-wide/non-bye/non-leg_bye
            if b.extra_type not in ("bye", "leg_bye", "wide"):
                entry["runs"] += b.runs
                if b.runs == 4:
                    entry["fours"] += 1
                elif b.runs == 6:
                    entry["sixes"] += 1
            if b.extra_type != "wide":
                entry["balls"] += 1

        if b.wickets > 0:
            out_name = b.wicket_player or b.batter_name
            if out_name:
                out_entry = batters.setdefault(
                    out_name,
                    {"name": out_name, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "is_out": False},
                )
                out_entry["is_out"] = True

        # Bowling stats
        if b.bowler_name:
            bw = bowlers.setdefault(
                b.bowler_name,
                {"name": b.bowler_name, "legal_balls": 0, "runs_conceded": 0, "wickets": 0},
            )
            if b.is_legal:
                bw["legal_balls"] += 1
            # Byes and leg-byes are not charged to the bowler
            if b.extra_type in ("bye", "leg_bye"):
                bw["runs_conceded"] += b.runs
            else:
                bw["runs_conceded"] += b.runs + b.extras
            if b.wickets > 0 and (b.wicket_kind or "").lower() != "run out":
                bw["wickets"] += b.wickets

        # Over summary
        key = (b.innings, b.over_number)
        ov = overs_map.setdefault(
            key,
            {"innings": b.innings, "over_number": b.over_number, "runs": 0, "wickets": 0, "balls": []},
        )
        ov["runs"] += b.runs + b.extras
        ov["wickets"] += b.wickets
        ov["balls"].append(ball_badge(b))

    batting_card = [
        BatterStat(
            name=v["name"],
            runs=v["runs"],
            balls=v["balls"],
            fours=v["fours"],
            sixes=v["sixes"],
            strike_rate=round((v["runs"] * 100.0) / v["balls"], 1) if v["balls"] > 0 else 0.0,
            is_out=v["is_out"],
            is_striker=(v["name"] == striker_name and not v["is_out"]),
        )
        for v in batters.values()
    ]
    batting_card.sort(key=lambda x: (-x.runs, x.balls, x.name))

    bowling_card = [
        BowlerStat(
            name=v["name"],
            legal_balls=v["legal_balls"],
            overs_display=format_overs(v["legal_balls"]),
            runs_conceded=v["runs_conceded"],
            wickets=v["wickets"],
            economy=round((v["runs_conceded"] * 6.0) / v["legal_balls"], 2) if v["legal_balls"] > 0 else 0.0,
        )
        for v in bowlers.values()
    ]
    bowling_card.sort(key=lambda x: (-x.wickets, x.economy, x.name))

    recent_overs = [
        OverSummary(**overs_map[k]) for k in sorted(overs_map.keys(), reverse=True)[:8]
    ]

    return batting_card, bowling_card, recent_overs


def recalculate_innings_from_balls(db: Session, match: Match, innings_number: int) -> MatchInnings:
    """Authoritative score recomputation from persisted Ball rows."""
    inn = (
        db.query(MatchInnings)
        .filter(MatchInnings.match_id == match.id, MatchInnings.innings_number == innings_number)
        .first()
    )
    if not inn:
        raise ValueError(f"Innings {innings_number} not found for match {match.id}")

    balls = (
        db.query(Ball)
        .filter(Ball.match_id == match.id, Ball.innings == innings_number)
        .order_by(Ball.seq.asc())
        .all()
    )
    total_runs = sum(b.runs + b.extras for b in balls)
    total_wickets = sum(b.wickets for b in balls)
    legal_balls = sum(1 for b in balls if b.is_legal)
    extras_total = sum(b.extras for b in balls)

    inn.total_runs = total_runs
    inn.total_wickets = total_wickets
    inn.legal_balls = legal_balls
    inn.extras_total = extras_total
    return inn


def get_open_prediction_over(db: Session, match: Match) -> Tuple[Optional[int], bool, Optional[str]]:
    """
    Returns (open_over_number, is_open, lock_reason).
    Fans predict the NEXT over before it begins.
    As soon as any ball in over k exists, over k is locked and over k+1 becomes open.
    """
    if match.status == "completed":
        return None, False, "Match is completed."
    if match.status == "innings_break":
        return 1, True, None

    inn_num = match.current_innings
    inn = (
        db.query(MatchInnings)
        .filter(MatchInnings.match_id == match.id, MatchInnings.innings_number == inn_num)
        .first()
    )
    if not inn:
        return None, False, "Innings not initialized."
    if inn.status == "completed":
        return None, False, "Current innings has ended."

    max_over_started = (
        db.query(Ball.over_number)
        .filter(Ball.match_id == match.id, Ball.innings == inn_num)
        .order_by(Ball.over_number.desc())
        .first()
    )
    if max_over_started is None:
        return 1, True, None

    next_over = max_over_started[0] + 1
    if next_over > match.overs_limit:
        return None, False, "All overs in this innings have already started."
    return next_over, True, None
