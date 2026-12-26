"""Bowls one delivery and saves it, all in a single transaction."""
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Ball, Match
from app.services.predictions import settle
from app.simulator.lock import match_lock
from app.simulator.rules import batters_at_crease, is_legal, random_outcome, summarise

DEMO_ID = "demo"
TEAMS = {
    "Royal Falcons": [
        "Arjun Rao", "Kabir Sen", "Vivaan Joshi", "Ishan Nair", "Rohan Das", "Dev Malhotra",
        "Neil Kapoor", "Aarav Pillai", "Yash Verma", "Sameer Khan", "Tarun Bose",
    ],
    "Coastal Sharks": [
        "Aditya Menon", "Rahul Shetty", "Karan Gill", "Manav Iyer", "Nikhil Roy", "Varun Dutt",
        "Pranav Kulkarni", "Harsh Mehta", "Zaid Ali", "Om Prakash", "Jay Fernandes",
    ],
}


def ensure_demo_match() -> None:
    with SessionLocal.begin() as db:
        if db.get(Match, DEMO_ID) is None:
            team_a, team_b = TEAMS
            db.add(Match(id=DEMO_ID, team_a=team_a, team_b=team_b))


def innings_balls(db: Session, match: Match) -> list[Ball]:
    query = select(Ball).where(
        Ball.match_id == match.id,
        Ball.game_no == match.game_no,
        Ball.innings == match.innings,
    ).order_by(Ball.seq)
    return list(db.scalars(query))


def innings_over(match: Match, score: dict) -> bool:
    return (
        score["wickets"] >= 10
        or score["legal_balls"] >= match.overs_limit * 6
        or (match.target is not None and score["runs"] >= match.target)
    )


def bowl_next_ball(rng: random.Random) -> int:
    with match_lock, SessionLocal.begin() as db:
        match = db.get(Match, DEMO_ID, with_for_update=True)
        balls = innings_balls(db, match)
        score = summarise(balls)

        if innings_over(match, score):
            if match.innings == 1:
                match.innings, match.target = 2, score["runs"] + 1
            else:
                match.game_no, match.innings, match.target = match.game_no + 1, 1, None
            balls, score = [], summarise([])

        batting, bowling = match.team_a, match.team_b
        if match.innings == 2:
            batting, bowling = bowling, batting

        striker, non_striker = batters_at_crease(balls, TEAMS[batting])
        over_no = score["legal_balls"] // 6
        # Five bowlers in rotation: no consecutive overs and at most 4 in 20.
        bowler = TEAMS[bowling][-5:][over_no % 5]
        outcome = random_outcome(rng)
        match.last_seq += 1

        ball = Ball(
            match_id=match.id, seq=match.last_seq, game_no=match.game_no,
            innings=match.innings, over_no=over_no,
            ball_no=score["legal_balls"] % 6 + 1,
            striker=striker, non_striker=non_striker, bowler=bowler,
            dismissed=striker if outcome["is_wicket"] else None,
            **outcome,
        )
        ball.commentary = describe(ball)
        db.add(ball)

        score = summarise([*balls, ball])
        match.runs, match.wickets = score["runs"], score["wickets"]
        match.legal_balls = score["legal_balls"]
        finished = match.innings == 2 and innings_over(match, score)
        match.status = "completed" if finished else "live"
        settle(db, match, [*balls, ball])  # same transaction as the ball
        return match.last_seq


def describe(ball: Ball) -> str:
    start = f"{ball.bowler} to {ball.striker}: "
    if ball.is_wicket:
        return start + f"OUT, {ball.wicket_type}!"
    if not is_legal(ball) or ball.extra_type:
        name = ball.extra_type.replace("_", "-")
        bat = f" and {ball.runs_bat} off the bat" if ball.runs_bat else ""
        return start + f"{name}, {ball.extra_runs} extra{bat}."
    words = {0: "no run.", 4: "FOUR!", 6: "SIX!"}
    return start + words.get(ball.runs_bat, f"{ball.runs_bat} run(s).")
