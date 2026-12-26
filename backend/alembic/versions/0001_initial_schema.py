"""Initial Krikbuzz Live schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-26 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="fan"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('fan', 'admin')", name="ck_users_role"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    op.create_table(
        "matches",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("series_name", sa.String(length=200), nullable=True),
        sa.Column("venue", sa.String(length=200), nullable=True),
        sa.Column("format", sa.String(length=20), nullable=False, server_default="T20"),
        sa.Column("team_a", sa.String(length=100), nullable=False),
        sa.Column("team_a_short", sa.String(length=10), nullable=False),
        sa.Column("team_b", sa.String(length=100), nullable=False),
        sa.Column("team_b_short", sa.String(length=10), nullable=False),
        sa.Column("overs_limit", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="upcoming"),
        sa.Column("current_innings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("toss_info", sa.String(length=255), nullable=True),
        sa.Column("result_text", sa.String(length=255), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("team_a_players", sa.JSON(), nullable=False),
        sa.Column("team_b_players", sa.JSON(), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('upcoming', 'live', 'innings_break', 'completed')",
            name="ck_matches_status",
        ),
        sa.CheckConstraint("current_innings IN (1, 2)", name="ck_matches_innings"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_matches_status", "matches", ["status"], unique=False)

    op.create_table(
        "match_innings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("batting_team", sa.String(length=100), nullable=False),
        sa.Column("bowling_team", sa.String(length=100), nullable=False),
        sa.Column("total_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_wickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("legal_balls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("target", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="not_started"),
        sa.Column("striker_name", sa.String(length=100), nullable=True),
        sa.Column("non_striker_name", sa.String(length=100), nullable=True),
        sa.Column("current_bowler", sa.String(length=100), nullable=True),
        sa.Column("partnership_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("partnership_balls", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("innings_number IN (1, 2)", name="ck_innings_number"),
        sa.CheckConstraint(
            "status IN ('not_started', 'in_progress', 'completed')",
            name="ck_innings_status",
        ),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "innings_number", name="uq_match_innings_number"),
    )
    op.create_index("ix_match_innings_match_id", "match_innings", ["match_id"], unique=False)

    op.create_table(
        "balls",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("ball_number", sa.Integer(), nullable=False),
        sa.Column("runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extra_type", sa.String(length=20), nullable=True),
        sa.Column("wickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_legal", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("batter_name", sa.String(length=100), nullable=True),
        sa.Column("non_striker_name", sa.String(length=100), nullable=True),
        sa.Column("bowler_name", sa.String(length=100), nullable=True),
        sa.Column("wicket_player", sa.String(length=100), nullable=True),
        sa.Column("wicket_kind", sa.String(length=40), nullable=True),
        sa.Column("commentary", sa.Text(), nullable=False, server_default=""),
        sa.Column("commentary_source", sa.String(length=20), nullable=False, server_default="fallback"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("runs >= 0", name="ck_balls_runs_non_negative"),
        sa.CheckConstraint("extras >= 0", name="ck_balls_extras_non_negative"),
        sa.CheckConstraint("wickets >= 0", name="ck_balls_wickets_non_negative"),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
    )
    op.create_index("ix_balls_match_id", "balls", ["match_id"], unique=False)
    op.create_index("ix_balls_match_seq", "balls", ["match_id", "seq"], unique=False)
    op.create_index(
        "ix_balls_match_innings_over",
        "balls",
        ["match_id", "innings", "over_number"],
        unique=False,
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(length=10), nullable=False),
        sa.Column("actual_runs", sa.Integer(), nullable=True),
        sa.Column("actual_bucket", sa.String(length=10), nullable=True),
        sa.Column("points", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name="ck_predictions_bucket"),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over_number",
            name="uq_predictions_user_match_innings_over",
        ),
    )
    op.create_index("ix_predictions_user_id", "predictions", ["user_id"], unique=False)
    op.create_index("ix_predictions_match_id", "predictions", ["match_id"], unique=False)
    op.create_index(
        "ix_predictions_match_innings_over",
        "predictions",
        ["match_id", "innings", "over_number"],
        unique=False,
    )

    op.create_table(
        "over_scores",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("total_runs", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(length=10), nullable=False),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "match_id",
            "innings",
            "over_number",
            name="uq_over_scores_match_innings_over",
        ),
    )
    op.create_index("ix_over_scores_match_id", "over_scores", ["match_id"], unique=False)

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_messages_user_id", "chat_messages", ["user_id"], unique=False)
    op.create_index("ix_chat_messages_match_id", "chat_messages", ["match_id"], unique=False)
    op.create_index(
        "ix_chat_messages_match_created",
        "chat_messages",
        ["match_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("over_scores")
    op.drop_table("predictions")
    op.drop_table("balls")
    op.drop_table("match_innings")
    op.drop_table("matches")
    op.drop_table("users")
