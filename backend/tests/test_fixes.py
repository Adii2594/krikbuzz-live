from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.match import Match
from app.schemas.prediction import PredictionCreateRequest
from app.scripts.seed import seed_database
from app.services.simulator import record_delivery_sync, reset_match_data


def test_seq_keeps_increasing_after_demo_replay(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'seq.db').as_posix()}")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, autoflush=False)() as db:
        seed_database(db)
        record_delivery_sync(db, "demo")
        reset_match_data(db, "demo")
        first = db.get(Match, "demo").last_seq
        assert first > 0
        record_delivery_sync(db, "demo")
        reset_match_data(db, "demo")
        assert db.get(Match, "demo").last_seq == first + 1


def test_prediction_body_accepts_over():
    body = {"innings": 1, "over": 5, "bucket": "6-10"}
    assert PredictionCreateRequest(**body).over_number == 5
