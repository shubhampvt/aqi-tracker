"""
Fetch hourly air-quality data for major Indian cities from the free
Open-Meteo Air Quality API (no API key needed) and store it in SQLite.

Usage:
    python src/fetch_data.py --days 30    # first run: backfill 30 days
    python src/fetch_data.py              # later runs: last 3 days (upsert)
"""
import argparse
import sqlite3
from pathlib import Path

import pandas as pd
import requests

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "aqi.db"
URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

CITIES = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Pune": (18.5204, 73.8567),
    "Bengaluru": (12.9716, 77.5946),
    "Kolkata": (22.5726, 88.3639),
    "Chennai": (13.0827, 80.2707),
}


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aqi_readings (
            city      TEXT NOT NULL,
            timestamp TEXT NOT NULL,   -- IST, format YYYY-MM-DDTHH:MM
            pm10      REAL,
            pm2_5     REAL,
            us_aqi    REAL,
            PRIMARY KEY (city, timestamp)
        )
        """
    )


def fetch_city(city: str, lat: float, lon: float, days: int) -> pd.DataFrame:
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm10,pm2_5,us_aqi",
        "past_days": days,
        "forecast_days": 1,
        "timezone": "Asia/Kolkata",
    }
    resp = requests.get(URL, params=params, timeout=30)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json()["hourly"]).rename(columns={"time": "timestamp"})
    df["city"] = city

    # API also returns future hours of today; keep only hours that have passed
    now_ist = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    df = df[pd.to_datetime(df["timestamp"]) <= now_ist]
    return df[["city", "timestamp", "pm10", "pm2_5", "us_aqi"]]


def save(conn: sqlite3.Connection, df: pd.DataFrame) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO aqi_readings VALUES (?, ?, ?, ?, ?)",
        df.where(df.notna(), None).values.tolist(),
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=3, help="past days to fetch (max 92)")
    args = parser.parse_args()

    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    for city, (lat, lon) in CITIES.items():
        try:
            df = fetch_city(city, lat, lon, args.days)
            save(conn, df)
            print(f"[OK]   {city}: {len(df)} rows")
        except Exception as exc:  # keep going if one city fails
            print(f"[FAIL] {city}: {exc}")

    total = conn.execute("SELECT COUNT(*) FROM aqi_readings").fetchone()[0]
    print(f"Total rows in database: {total}")
    conn.close()


if __name__ == "__main__":
    main()
