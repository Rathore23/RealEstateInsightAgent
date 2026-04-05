"""
ingest.py — Load properties.csv into SQLite (properties.db).

Run:  python ingest.py
"""

import csv
import logging
import os
import sqlite3
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

CSV_PATH = os.environ.get("CSV_PATH", "./data/properties.csv")
DB_PATH = os.environ.get("DB_PATH", "./properties.db")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS properties (
    property_id    INTEGER PRIMARY KEY,
    location       TEXT    NOT NULL,
    asset_type     TEXT    NOT NULL,
    expected_yield REAL    NOT NULL,
    occupancy_rate REAL    NOT NULL,
    tenant_name    TEXT    NOT NULL,
    esg_score      REAL    NOT NULL
);
"""

INSERT_ROW = """
INSERT OR REPLACE INTO properties
    (property_id, location, asset_type, expected_yield, occupancy_rate, tenant_name, esg_score)
VALUES
    (?, ?, ?, ?, ?, ?, ?);
"""


def ingest(csv_path: str = CSV_PATH, db_path: str = DB_PATH) -> int:
    if not os.path.exists(csv_path):
        logger.error("CSV file not found: %s", csv_path)
        sys.exit(1)

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(CREATE_TABLE)

        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = [
                (
                    int(row["property_id"]),
                    row["location"],
                    row["asset_type"],
                    float(row["expected_yield"]),
                    float(row["occupancy_rate"]),
                    row["tenant_name"],
                    float(row["esg_score"]),
                )
                for row in reader
            ]

        cursor.executemany(INSERT_ROW, rows)
        conn.commit()
        logger.info("Ingested %d properties into %s", len(rows), db_path)
        return len(rows)
    finally:
        conn.close()


if __name__ == "__main__":
    ingest()
