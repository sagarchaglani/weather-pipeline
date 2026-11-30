"""Step 1 of the pipeline: extract raw weather data from Open-Meteo and save it as JSON.

Run:
    pip install requests
    python fetch_weather.py
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import requests

API_URL = "https://api.open-meteo.com/v1/forecast"
RAW_DIR = Path("data/raw")

# Change or add cities as you like: name -> (latitude, longitude)
CITIES = {
    "karachi": (24.8607, 67.0011),
    "lahore": (31.5204, 74.3587),
    "islamabad": (33.6844, 73.0479),
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def fetch_city(name: str, lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation",
        "past_days": 7,
        "forecast_days": 1,
        "timezone": "Asia/Karachi",
    }
    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for name, (lat, lon) in CITIES.items():
        try:
            data = fetch_city(name, lat, lon)
        except requests.RequestException as exc:
            logging.error("Failed to fetch %s: %s", name, exc)
            continue

        out_path = RAW_DIR / f"{name}_{stamp}.json"
        out_path.write_text(json.dumps(data, indent=2))
        logging.info("Saved %s (%d hourly rows)", out_path, len(data["hourly"]["time"]))


if __name__ == "__main__":
    main()
