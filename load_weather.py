import json
import logging
from datetime import datetime
from pathlib import Path
import os
import psycopg

DB = os.environ["WEATHER_DB_URL"]

RAW_DIR = Path("data/raw")
DB = "host=localhost port=5432 dbname=weather user=postgres password=postgres"

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS raw_weather (
    city TEXT NOT NULL,
    observed_at TIMESTAMP NOT NULL,
    temperature_c DOUBLE PRECISION,
    humidity_pct DOUBLE PRECISION,
    precipitation_mm DOUBLE PRECISION,
    source_file TEXT,
    loaded_at TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (city, observed_at)
);
"""

UPSERT = """
INSERT INTO raw_weather
    (city, observed_at, temperature_c, humidity_pct, precipitation_mm, source_file)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (city, observed_at) DO UPDATE SET
    temperature_c = EXCLUDED.temperature_c,
    humidity_pct = EXCLUDED.humidity_pct,
    precipitation_mm = EXCLUDED.precipitation_mm,
    source_file = EXCLUDED.source_file,
    loaded_at = now();
"""

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def rows_from_file(path):
    city = path.name.split("_")[0]
    hourly = json.loads(path.read_text())["hourly"]
    for t, temp, hum, rain in zip(
        hourly["time"],
        hourly["temperature_2m"],
        hourly["relative_humidity_2m"],
        hourly["precipitation"],
    ):
        yield (city, datetime.fromisoformat(t), temp, hum, rain, path.name)


def main():
    files = sorted(RAW_DIR.glob("*.json"))
    if not files:
        logging.error("No JSON files in %s. Run fetch_weather.py first.", RAW_DIR)
        return

    with psycopg.connect(DB) as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLE)
            for path in files:
                rows = list(rows_from_file(path))
                cur.executemany(UPSERT, rows)
                logging.info("Loaded %d rows from %s", len(rows), path.name)
        conn.commit()


if __name__ == "__main__":
    main()
