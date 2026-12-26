import os
import tempfile
import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Configure deterministic fallback environment BEFORE importing app
os.environ["ENVIRONMENT"] = "test"
os.environ["AI_PROVIDER"] = "mock"
os.environ["REDIS_ALLOW_FALLBACK"] = "true"
os.environ["SIMULATOR_AUTO_START"] = "false"

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.redis_client import InMemoryRedisAdapter, redis_manager
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models.match import Match, MatchInnings
from app.models.user import User
from app.services.simulator import simulator_manager


@pytest.fixture()
def test_db_bundle(tmp_path):
    db_file = tmp_path / f"krikbuzz_test_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)

    @event.listens_for(engine, "connect")
    def _pragma(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    yield engine, TestingSession, db_url

    engine.dispose()


@pytest.fixture()
def fake_redis():
    adapter = InMemoryRedisAdapter()
    redis_manager.set_client(adapter, backend="test_memory")
    return adapter


@pytest.fixture()
def app_instance(test_db_bundle, fake_redis, monkeypatch):
    engine, TestingSession, _db_url = test_db_bundle

    # Patch SessionLocal used in WS router, seed, and simulator
    import app.core.database as db_mod
    import app.main as main_mod
    import app.routers.ws as ws_mod
    import app.services.simulator as sim_mod

    monkeypatch.setattr(db_mod, "engine", engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestingSession)
    monkeypatch.setattr(main_mod, "engine", engine)
    monkeypatch.setattr(main_mod, "SessionLocal", TestingSession)
    monkeypatch.setattr(ws_mod, "SessionLocal", TestingSession)
    monkeypatch.setattr(sim_mod, "SessionLocal", TestingSession)
    simulator_manager.set_session_factory(TestingSession)

    # Seed minimal clean demo match and users inside test DB
    db = TestingSession()
    try:
        admin = User(
            name="Test Admin",
            email="admin@test.local",
            hashed_password=hash_password("AdminPass123!"),
            role="admin",
        )
        fan1 = User(
            name="Fan One",
            email="fan1@test.local",
            hashed_password=hash_password("FanPass123!"),
            role="fan",
        )
        fan2 = User(
            name="Fan Two",
            email="fan2@test.local",
            hashed_password=hash_password("FanPass123!"),
            role="fan",
        )
        db.add_all([admin, fan1, fan2])

        demo = Match(
            id="demo",
            title="India vs Australia — Test Match",
            series_name="Test Series",
            venue="Test Stadium",
            format="T20",
            team_a="India",
            team_a_short="IND",
            team_b="Australia",
            team_b_short="AUS",
            overs_limit=5,
            status="live",
            current_innings=1,
            toss_info="India won the toss and batted first",
            is_demo=True,
            team_a_players=[f"IND Batter {i}" for i in range(1, 12)],
            team_b_players=[f"AUS Bowler {i}" for i in range(1, 12)],
        )
        db.add(demo)
        db.flush()
        db.add_all(
            [
                MatchInnings(
                    match_id="demo",
                    innings_number=1,
                    batting_team="India",
                    bowling_team="Australia",
                    status="in_progress",
                    striker_name="IND Batter 1",
                    non_striker_name="IND Batter 2",
                    current_bowler="AUS Bowler 11",
                ),
                MatchInnings(
                    match_id="demo",
                    innings_number=2,
                    batting_team="Australia",
                    bowling_team="India",
                    status="not_started",
                    striker_name="AUS Bowler 1",
                    non_striker_name="AUS Bowler 2",
                    current_bowler="IND Batter 11",
                ),
            ]
        )
        db.commit()
    finally:
        db.close()

    app = create_app()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return app, TestingSession


@pytest.fixture()
def client(app_instance):
    app, _TestingSession = app_instance
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def db_session(app_instance):
    _app, TestingSession = app_instance
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def admin_headers(db_session):
    admin = db_session.query(User).filter(User.email == "admin@test.local").first()
    token = create_access_token(subject=admin.id, role=admin.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def fan1_headers(db_session):
    fan = db_session.query(User).filter(User.email == "fan1@test.local").first()
    token = create_access_token(subject=fan.id, role=fan.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def fan2_headers(db_session):
    fan = db_session.query(User).filter(User.email == "fan2@test.local").first()
    token = create_access_token(subject=fan.id, role=fan.role)
    return {"Authorization": f"Bearer {token}"}
