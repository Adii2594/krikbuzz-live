"""Keep ball sequence numbers increasing across demo replays."""
from alembic import op
import sqlalchemy as sa

revision = "0002_match_last_seq"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = [c["name"] for c in sa.inspect(op.get_bind()).get_columns("matches")]
    if "last_seq" not in columns:
        op.add_column("matches", sa.Column("last_seq", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("matches", "last_seq")
