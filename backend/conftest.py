import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

_TEST_DB = Path(__file__).parent / "tests" / "test_properties.db"
_TEST_DB.parent.mkdir(exist_ok=True)

os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy-key-for-unit-tests")
os.environ.setdefault("API_KEY", "test-api-key")
os.environ.setdefault("DB_PATH", str(_TEST_DB))
os.environ.setdefault("RATE_LIMIT_REQUESTS", "5")
os.environ.setdefault("RATE_LIMIT_WINDOW", "60")
os.environ.setdefault("LOG_LEVEL", "WARNING")


def _seed_test_db() -> None:
    conn = sqlite3.connect(_TEST_DB)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS properties (
                property_id    INTEGER PRIMARY KEY,
                location       TEXT    NOT NULL,
                asset_type     TEXT    NOT NULL,
                expected_yield REAL    NOT NULL,
                occupancy_rate REAL    NOT NULL,
                tenant_name    TEXT    NOT NULL,
                esg_score      REAL    NOT NULL
            )
            """
        )
        conn.execute("DELETE FROM properties")
        conn.execute(
            "INSERT INTO properties VALUES (1, 'Mumbai', 'Office', 11.2, 95.0, 'Infosys Ltd', 82.5)"
        )
        conn.commit()
    finally:
        conn.close()


_seed_test_db()
