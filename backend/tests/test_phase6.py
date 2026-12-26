from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.models import Ball, Match, Prediction, User
from app.services.predictions import settle
from app.simulator import engine as sim

Base.metadata.create_all(engine)
URL = "/api/matches/demo/predictions"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        with SessionLocal.begin() as db:  # the throwaway test database only
            db.query(Prediction).delete()
            db.query(Ball).delete()
            match = db.get(Match, "demo")
            match.game_no, match.innings, match.target, match.last_seq = 1, 1, None, 0
            match.status = "live"
        yield test_client


def token(name, role="fan"):
    with SessionLocal.begin() as db:
        user = db.query(User).filter_by(username=name).first()
        if not user:
            user = User(username=name, email=f"{name}@t.com", password_hash="h", role=role)
            db.add(user)
            db.flush()
        return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def bowl(monkeypatch, runs, count=6, extra=None):
    outcome = {"runs_bat": 0 if extra else runs, "extra_type": extra,
               "extra_runs": runs if extra else 0, "is_wicket": False, "wicket_type": None}
    monkeypatch.setattr(sim, "random_outcome", lambda rng: dict(outcome))
    for _ in range(count):
        sim.bowl_next_ball(None)


def body(over, bucket="6-10"):
    return {"innings": 1, "over": over, "bucket": bucket}


def test_validation_locking_and_concurrency(client, monkeypatch):
    fan = token("p1")
    assert client.post(URL, json=body(2)).status_code == 401
    assert client.post(URL, json=body(2), headers=token("boss6", "admin")).status_code == 403
    assert client.post(URL, json=body(2, "7"), headers=fan).status_code == 422
    assert client.post(URL, json={**body(2), "points": 99}, headers=fan).status_code == 422
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(
            lambda _: client.post(URL, json=body(2), headers=fan).status_code, range(5)))
    assert sorted(codes) == [201, 409, 409, 409, 409]
    bowl(monkeypatch, 1, count=1)
    assert client.post(URL, json=body(1), headers=fan).status_code == 409
    assert client.get(f"{URL}/me", headers=fan).json()["open_over"] == 2


def test_scoring_and_leaderboard(client, monkeypatch):
    picks = {"amy": "6-10", "ben": "6-10", "cat": "0-5"}
    for name, bucket in picks.items():
        assert client.post(URL, json=body(1, bucket), headers=token(name)).status_code == 201
    assert client.post(URL, json=body(2, "11+"), headers=token("cat")).status_code == 201
    bowl(monkeypatch, 1)  # over 1: 6 runs
    bowl(monkeypatch, 1, count=1, extra="wide")  # extras count towards the over
    bowl(monkeypatch, 0)  # over 2: 1 run, so "11+" scores nothing
    board = client.get("/api/matches/demo/leaderboard").json()["entries"]
    got = [(e["username"], e["rank"], e["total_points"], e["correct_predictions"]) for e in board]
    assert got == [("amy", 1, 10, 1), ("ben", 1, 10, 1), ("cat", 3, 3, 0)]
    with SessionLocal.begin() as db:
        match = db.get(Match, "demo")
        for _ in range(2):
            settle(db, match, sim.innings_balls(db, match))
    assert client.get("/api/matches/demo/leaderboard").json()["entries"] == board
    assert client.get("/api/matches/none/leaderboard").status_code == 404
