"""Test configuration. Runs before the app is imported."""

import os
import tempfile
from pathlib import Path

_tmp_dir = tempfile.mkdtemp(prefix="vaani-test-")
_db_path = Path(_tmp_dir) / "test.db"

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path.as_posix()}"
os.environ["TOKEN_SECRET"] = "test-secret-not-for-production"
# Blank key so no test can reach the real Sarvam API.
os.environ["SARVAM_API_KEY"] = ""
