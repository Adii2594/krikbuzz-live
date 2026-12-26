"""Pure cricket rules: no database access, so they are easy to test."""
import random

from app.models import Ball

ILLEGAL = ("wide", "no_ball")


def is_legal(ball: Ball) -> bool:
    return ball.extra_type not in ILLEGAL


def summarise(balls: list[Ball]) -> dict:
    """Scoreboard for one innings, calculated only from its deliveries."""
    extras = {"wide": 0, "no_ball": 0, "bye": 0, "leg_bye": 0}
    for ball in balls:
        if ball.extra_type:
            extras[ball.extra_type] += ball.extra_runs
    runs = sum(b.runs_bat + b.extra_runs for b in balls)
    legal = sum(is_legal(b) for b in balls)
    return {
        "runs": runs,
        "wickets": sum(b.is_wicket for b in balls),
        "legal_balls": legal,
        "overs": f"{legal // 6}.{legal % 6}",
        "run_rate": round(runs * 6 / legal, 2) if legal else 0.0,
        "extras": {**extras, "total": sum(extras.values())},
    }


def batters_at_crease(balls: list[Ball], lineup: list[str]) -> tuple[str, str]:
    """Replays an innings to find who faces the next ball."""
    striker, other, next_in = lineup[0], lineup[1], 2
    legal = 0
    for ball in balls:
        # The automatic 1 run on a wide or no-ball is not run by the batters.
        ran = ball.runs_bat + ball.extra_runs - (ball.extra_type in ILLEGAL)
        if ran % 2:
            striker, other = other, striker
        if ball.is_wicket and next_in < len(lineup):
            striker, next_in = lineup[next_in], next_in + 1
        if is_legal(ball):
            legal += 1
            if legal % 6 == 0:
                striker, other = other, striker
    return striker, other


def random_outcome(rng: random.Random) -> dict:
    kind = rng.choices(
        ["bat", "wicket", "wide", "no_ball", "bye", "leg_bye"],
        weights=[86, 5, 4, 1, 1, 3],
    )[0]
    out = {"runs_bat": 0, "extra_type": None, "extra_runs": 0,
           "is_wicket": False, "wicket_type": None}
    if kind == "bat":
        out["runs_bat"] = rng.choices([0, 1, 2, 3, 4, 6], weights=[36, 36, 9, 1, 12, 6])[0]
    elif kind == "wicket":
        out.update(is_wicket=True, wicket_type=rng.choice(["bowled", "caught", "lbw"]))
    elif kind == "wide":
        out.update(extra_type=kind, extra_runs=rng.choices([1, 2, 5], weights=[90, 7, 3])[0])
    elif kind == "no_ball":
        out.update(extra_type=kind, extra_runs=1, runs_bat=rng.choice([0, 1, 2, 4, 6]))
    else:
        out.update(extra_type=kind, extra_runs=rng.choices([1, 2, 4], weights=[80, 10, 10])[0])
    return out
