import os
import tempfile
from pathlib import Path

# Tests always use a throwaway database.
db_file = Path(tempfile.mkdtemp()) / "test.db"
os.environ.update(
    DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
    JWT_SECRET="test-only-secret-test-only-secret-123",
    SIMULATOR_AUTOSTART="false",
    BALL_INTERVAL_SECONDS="2.5",
)
