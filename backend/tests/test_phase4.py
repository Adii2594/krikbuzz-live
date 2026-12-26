import os
import random
import tempfile
import time
from pathlib import Path

# A throwaway database, so your real data is never touched.
db_file = Path(tempfile.mkdtemp()) / "test.db"
os.environ.update(
    DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
    JWT_SECRET="test-only-secret-test-only-secret-123",
    SIMULATOR_AUTOSTART="false",
    BALL_INTERVAL_SECONDS="2.5",
)

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.models import Ball, User
from app.simulator.engine import bowl_next_ball
from app.simulator.rules import batters_at_crease, summarise

Base.metadata.create_all(engine)


def ball(runs=0, extra=None, extra_runs=0, out=False):
    return Ball(runs_bat=runs, extra_type=extra, extra_runs=extra_runs, is_wicket=out)


def test_scoring_and_strike():
    balls = [ball(1), ball(extra="wide", extra_runs=1), ball(extra="no_ball", extra_runs=1, runs=4),
             ball(extra="bye", extra_runs=2), ball(extra="leg_bye", extra_runs=1), ball(out=True)]
    score = summarise(balls)
    assert (score["runs"], score["wickets"], score["overs"]) == (10, 1, "0.4")
    assert score["extras"]["total"] == 5
    assert batters_at_crease([ball(1)], ["a", "b", "c"]) == ("b", "a")


def test_full_matches_follow_the_rules():
    with TestClient(app) as client:
        rng = random.Random(1)
        for _ in range(600):
            bowl_next_ball(rng)
        data = client.get("/api/matches/demo/balls?since=0&limit=1000").json()
        assert [b["seq"] for b in data["balls"]] == list(range(1, 601))
        assert max(b["game_no"] for b in data["balls"]) > 1
        with SessionLocal() as db:
            assert db.query(Ball).count() == 600
            for key in {(b.game_no, b.innings) for b in db.query(Ball)}:
                s = summarise(db.query(Ball).filter_by(game_no=key[0], innings=key[1]).all())
                assert s["wickets"] <= 10 and s["legal_balls"] <= 120
        assert len(client.get("/api/matches/demo/balls?since=595").json()["balls"]) == 5
        detail = client.get("/api/matches/demo").json()
        assert detail["last_seq"] == 600 and detail["scores"]
        assert client.get("/api/matches").json()[0]["id"] == "demo"
        assert client.get("/api/matches/none").status_code == 404


def test_simulator_controls():
    with SessionLocal.begin() as db:
        users = [User(username=r, email=f"{r}@x.com", password_hash="h", role=r)
                 for r in ("fan", "admin")]
        db.add_all(users)
        db.flush()
        fan, admin = ({"Authorization": f"Bearer {create_access_token(u.id, u.role)}"}
                      for u in users)
    url = "/api/admin/matches/demo/simulator"
    with TestClient(app) as client:
        assert client.post(url, json={"action": "start"}).status_code == 401
        assert client.post(url, json={"action": "start"}, headers=fan).status_code == 403
        before = client.get("/api/matches/demo").json()["last_seq"]
        assert client.post(url, json={"action": "start"}, headers=admin).json()["changed"]
        assert not client.post(url, json={"action": "start"}, headers=admin).json()["changed"]
        time.sleep(5.5)  # balls at 0s, 2.5s and 5s: exactly three with one loop
        assert client.post(url, json={"action": "stop"}, headers=admin).json()["running"] is False
        after = client.get("/api/matches/demo").json()["last_seq"]
        assert after - before == 3
        time.sleep(3)
        assert client.get("/api/matches/demo").json()["last_seq"] == after
