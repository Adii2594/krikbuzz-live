"""Idempotent database seed script for Krikbuzz Live."""
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.ball import Ball
from app.models.match import Match, MatchInnings
from app.models.user import User
from app.services.simulator import record_delivery_sync

INDIA_SQUAD = [
    "R. Sharma", "V. Kohli", "S. Yadav", "R. Pant", "H. Pandya",
    "R. Jadeja", "A. Patel", "K. Yadav", "M. Shami", "A. Singh", "J. Bumrah",
]
AUSTRALIA_SQUAD = [
    "T. Head", "D. Warner", "M. Marsh", "G. Maxwell", "M. Stoinis",
    "T. David", "M. Wade", "P. Cummins", "M. Starc", "A. Zampa", "J. Hazlewood",
]
ENGLAND_SQUAD = [
    "P. Salt", "J. Buttler", "W. Jacks", "J. Bairstow", "H. Brook",
    "L. Livingstone", "S. Curran", "C. Jordan", "A. Rashid", "M. Wood", "J. Archer",
]
SA_SQUAD = [
    "Q. de Kock", "R. Hendricks", "A. Markram", "H. Klaasen", "D. Miller",
    "T. Stubbs", "M. Jansen", "K. Maharaj", "K. Rabada", "A. Nortje", "T. Shamsi",
]
NZ_SQUAD = [
    "D. Conway", "F. Allen", "K. Williamson", "D. Mitchell", "G. Phillips",
    "M. Chapman", "M. Santner", "T. Southee", "T. Boult", "L. Ferguson", "I. Sodhi",
]
PAK_SQUAD = [
    "M. Rizwan", "B. Azam", "F. Zaman", "S. Khan", "I. Ahmed",
    "A. Khan", "I. Wasim", "S. Afridi", "N. Shah", "H. Rauf", "A. Afridi",
]


def seed_database(db: Session) -> None:
    now = datetime.now(timezone.utc)

    # 1. Seed default admin user (idempotent)
    admin_email = settings.SEED_ADMIN_EMAIL.strip().lower()
    if settings.SEED_ADMIN_PASSWORD and not db.query(User).filter(User.email == admin_email).first():
        db.add(
            User(
                name=settings.SEED_ADMIN_NAME,
                email=admin_email,
                hashed_password=hash_password(settings.SEED_ADMIN_PASSWORD),
                role="admin",
            )
        )

    # 2. Seed sample fan accounts for realistic leaderboard experience
    sample_fans = [
        ("Aarav Mehta", "aarav@krikbuzz.live", "FanPass123!"),
        ("Priya Nair", "priya@krikbuzz.live", "FanPass123!"),
        ("Liam Cooper", "liam@krikbuzz.live", "FanPass123!"),
    ]
    # Sample accounts have a public password, so they exist only in development.
    for name, email, pwd in (sample_fans if settings.ENVIRONMENT == "development" else []):
        if not db.query(User).filter(User.email == email).first():
            db.add(User(name=name, email=email, hashed_password=hash_password(pwd), role="fan"))
    db.commit()

    # 3. Seed featured live demo match (`demo`)
    if not db.query(Match).filter(Match.id == "demo").first():
        demo = Match(
            id="demo",
            title="India vs Australia — 3rd T20I (Live Demo)",
            series_name="Border-Gavaskar T20 Series",
            venue="Melbourne Cricket Ground",
            format="T20",
            team_a="India",
            team_a_short="IND",
            team_b="Australia",
            team_b_short="AUS",
            overs_limit=20,
            status="live",
            current_innings=1,
            toss_info="India won the toss and elected to bat first",
            is_demo=True,
            team_a_players=INDIA_SQUAD,
            team_b_players=AUSTRALIA_SQUAD,
            start_time=now - timedelta(minutes=25),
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
                    striker_name=INDIA_SQUAD[0],
                    non_striker_name=INDIA_SQUAD[1],
                    current_bowler=AUSTRALIA_SQUAD[-1],
                ),
                MatchInnings(
                    match_id="demo",
                    innings_number=2,
                    batting_team="Australia",
                    bowling_team="India",
                    status="not_started",
                    striker_name=AUSTRALIA_SQUAD[0],
                    non_striker_name=AUSTRALIA_SQUAD[1],
                    current_bowler=INDIA_SQUAD[-1],
                ),
            ]
        )
        db.commit()

        # Seed initial opening over (6 legal balls) so scoreboard & commentary look alive immediately
        opening_over = [
            {"runs": 1, "extras": 0, "wickets": 0, "is_legal": True},
            {"runs": 4, "extras": 0, "wickets": 0, "is_legal": True},
            {"runs": 0, "extras": 0, "wickets": 0, "is_legal": True},
            {"runs": 0, "extras": 1, "extra_type": "wide", "wickets": 0, "is_legal": False},
            {"runs": 2, "extras": 0, "wickets": 0, "is_legal": True},
            {"runs": 6, "extras": 0, "wickets": 0, "is_legal": True},
            {"runs": 1, "extras": 0, "wickets": 0, "is_legal": True},
        ]
        for ev in opening_over:
            record_delivery_sync(db, "demo", outcome=ev)

    # 4. Seed an upcoming match
    if not db.query(Match).filter(Match.id == "eng-vs-sa-t20").first():
        m2 = Match(
            id="eng-vs-sa-t20",
            title="England vs South Africa — 1st T20I",
            series_name="Champions Bilateral Cup",
            venue="Lord's Cricket Ground, London",
            format="T20",
            team_a="England",
            team_a_short="ENG",
            team_b="South Africa",
            team_b_short="SA",
            overs_limit=20,
            status="upcoming",
            current_innings=1,
            toss_info="Toss scheduled 30 mins before start",
            is_demo=False,
            team_a_players=ENGLAND_SQUAD,
            team_b_players=SA_SQUAD,
            start_time=now + timedelta(hours=5),
        )
        db.add(m2)
        db.flush()
        db.add_all(
            [
                MatchInnings(
                    match_id=m2.id,
                    innings_number=1,
                    batting_team="England",
                    bowling_team="South Africa",
                    status="not_started",
                    striker_name=ENGLAND_SQUAD[0],
                    non_striker_name=ENGLAND_SQUAD[1],
                    current_bowler=SA_SQUAD[-1],
                ),
                MatchInnings(
                    match_id=m2.id,
                    innings_number=2,
                    batting_team="South Africa",
                    bowling_team="England",
                    status="not_started",
                    striker_name=SA_SQUAD[0],
                    non_striker_name=SA_SQUAD[1],
                    current_bowler=ENGLAND_SQUAD[-1],
                ),
            ]
        )
        db.commit()

    # 5. Seed a completed match with full real stored balls
    if not db.query(Match).filter(Match.id == "nz-vs-pak-t5").first():
        m3 = Match(
            id="nz-vs-pak-t5",
            title="New Zealand vs Pakistan — Super Clash",
            series_name="Tri-Nation Knockout",
            venue="Eden Park, Auckland",
            format="T2",
            team_a="New Zealand",
            team_a_short="NZ",
            team_b="Pakistan",
            team_b_short="PAK",
            overs_limit=2,
            status="live",
            current_innings=1,
            toss_info="New Zealand won the toss and batted first",
            is_demo=False,
            team_a_players=NZ_SQUAD,
            team_b_players=PAK_SQUAD,
            start_time=now - timedelta(hours=4),
        )
        db.add(m3)
        db.flush()
        db.add_all(
            [
                MatchInnings(
                    match_id=m3.id,
                    innings_number=1,
                    batting_team="New Zealand",
                    bowling_team="Pakistan",
                    status="in_progress",
                    striker_name=NZ_SQUAD[0],
                    non_striker_name=NZ_SQUAD[1],
                    current_bowler=PAK_SQUAD[-1],
                ),
                MatchInnings(
                    match_id=m3.id,
                    innings_number=2,
                    batting_team="Pakistan",
                    bowling_team="New Zealand",
                    status="not_started",
                    striker_name=PAK_SQUAD[0],
                    non_striker_name=PAK_SQUAD[1],
                    current_bowler=NZ_SQUAD[-1],
                ),
            ]
        )
        db.commit()

        # Innings 1: 12 balls -> 19/1
        inn1_seq = [
            {"runs": 4, "is_legal": True}, {"runs": 1, "is_legal": True}, {"runs": 0, "is_legal": True},
            {"runs": 2, "is_legal": True}, {"runs": 0, "wickets": 1, "wicket_kind": "caught", "is_legal": True}, {"runs": 1, "is_legal": True},
            {"runs": 6, "is_legal": True}, {"runs": 0, "is_legal": True}, {"runs": 1, "is_legal": True},
            {"runs": 2, "is_legal": True}, {"runs": 1, "is_legal": True}, {"runs": 1, "is_legal": True},
        ]
        # Innings 2: chase 20 -> 20/1 in 1.5 overs
        inn2_seq = [
            {"runs": 1, "is_legal": True}, {"runs": 4, "is_legal": True}, {"runs": 0, "is_legal": True},
            {"runs": 2, "is_legal": True}, {"runs": 1, "is_legal": True}, {"runs": 0, "wickets": 1, "wicket_kind": "bowled", "is_legal": True},
            {"runs": 4, "is_legal": True}, {"runs": 2, "is_legal": True}, {"runs": 0, "is_legal": True},
            {"runs": 2, "is_legal": True}, {"runs": 4, "is_legal": True},
        ]
        for ev in inn1_seq + inn2_seq:
            record_delivery_sync(db, m3.id, outcome=ev)


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed_database(session)
        print("Seed completed successfully.")
    finally:
        session.close()
