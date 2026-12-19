"""Create the demo files in data/demo/.

Two ways to run it (from the project root folder):

    python scripts/make_demo_data.py --live     # save REAL data right now (needs FIRMS_MAP_KEY)
    python scripts/make_demo_data.py --sample   # write a realistic SAMPLE week (no internet)

The repository ships with the --sample files so the app works on day one.
Run --live during a high-smog day so the demo shows real data, then commit the files.
"""

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from config import settings  # noqa: E402
from config.cities import CITIES  # noqa: E402

DEMO = ROOT / "data" / "demo"


def save(fires: pd.DataFrame, conditions: dict, captured_at: str, note: str) -> None:
    DEMO.mkdir(parents=True, exist_ok=True)
    fires.to_csv(DEMO / "demo_fires.csv", index=False)
    with open(DEMO / "demo_city_air.json", "w", encoding="utf-8") as f:
        json.dump({"captured_at": captured_at, "cities": conditions}, f, indent=2)
    with open(DEMO / "demo_conditions.json", "w", encoding="utf-8") as f:
        json.dump({"captured_at": captured_at, "note": note, "fire_rows": int(len(fires)),
                   "fetch_bbox": settings.FETCH_BBOX}, f, indent=2)
    if not (DEMO / "demo_ai_outputs.json").exists():
        with open(DEMO / "demo_ai_outputs.json", "w", encoding="utf-8") as f:
            json.dump({"briefs": {}, "triage": {}}, f, indent=2)
    print(f"Saved {len(fires)} fire rows and conditions for {len(conditions)} cities to {DEMO}")


def make_live() -> None:
    from data import air_quality_client, firms_client, weather_client
    from utils.secrets import get_secret

    key = get_secret("FIRMS_MAP_KEY")
    if not key:
        sys.exit("FIRMS_MAP_KEY not found. Put it in .streamlit/secrets.toml first.")
    fires = firms_client.fetch_fires(settings.FETCH_BBOX, settings.MAX_FIRMS_DAYS, key)
    winds = weather_client.fetch_wind_many(CITIES)
    airs = air_quality_client.fetch_air_quality_many(CITIES)
    conditions = {c["name"]: {"wind": winds[c["name"]], "air": airs[c["name"]]} for c in CITIES}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    save(fires, conditions, f"live capture {now}", "Real data saved from NASA FIRMS and Open-Meteo.")


# (lat, lon, days active, typical FRP in MW, detections per day)
SAMPLE_CLUSTERS = [
    (31.58, 74.98, 4, 38, 4),   # east of the border, upwind of Lahore
    (31.42, 74.62, 1, 30, 3),   # border fields south-east of Lahore
    (31.30, 74.70, 3, 16, 2),
    (30.66, 74.74, 1, 36, 2),
    (31.06, 74.26, 1, 8, 1),
    (31.76, 73.96, 2, 12, 2),
    (30.86, 73.46, 1, 22, 2),
    (31.96, 74.06, 1, 6, 1),
    (32.26, 74.30, 3, 14, 2),
    (31.30, 73.00, 1, 18, 2),
    (30.70, 73.26, 2, 11, 1),
    (30.26, 71.66, 2, 15, 2),
    (30.90, 75.86, 5, 30, 5),   # Indian Punjab
    (30.40, 75.30, 4, 26, 4),
    (29.96, 76.50, 3, 33, 3),
    (31.10, 75.40, 4, 28, 3),
    (32.56, 74.70, 1, 9, 1),
    (33.40, 73.20, 1, 5, 1),
]

SAMPLE_CONDITIONS = {  # wind from the east-south-east, typical of a November smog episode
    "Lahore": (110, 9, 285, 340, 377),
    "Faisalabad": (100, 7, 190, 240, 239),
    "Rawalpindi": (130, 5, 120, 170, 184),
    "Islamabad": (135, 5, 98, 140, 173),
    "Gujranwala": (115, 8, 225, 280, 275),
    "Multan": (95, 6, 140, 190, 195),
    "Sialkot": (120, 8, 160, 210, 210),
    "Sheikhupura": (105, 8, 240, 300, 290),
    "Kasur": (95, 10, 265, 320, 330),
    "Sahiwal": (100, 7, 150, 200, 200),
}


def make_sample() -> None:
    rng = np.random.default_rng(42)
    start = date(2026, 11, 10)
    rows = []
    for lat, lon, n_days, frp, per_day in SAMPLE_CLUSTERS:
        for d in range(5 - n_days, 5):
            day = start + timedelta(days=d)
            for _ in range(per_day):
                rows.append({
                    "lat": round(lat + rng.uniform(-0.004, 0.004), 5),
                    "lon": round(lon + rng.uniform(-0.004, 0.004), 5),
                    "acq_date": day.isoformat(),
                    "acq_time": rng.choice(["0812", "0830", "2018", "2036"]),
                    "frp": round(max(1.0, rng.normal(frp, frp * 0.25)), 2),
                    "confidence": rng.choice(["n", "n", "h", "l"]),
                    "satellite": "N",
                    "daynight": "D",
                })
    fires = pd.DataFrame(rows)
    conditions = {}
    for c in CITIES:
        wdir, wspd, pm25, pm10, aqi = SAMPLE_CONDITIONS[c["name"]]
        conditions[c["name"]] = {
            "wind": {"speed_kmh": wspd, "direction_from_deg": wdir, "time": "2026-11-14T13:00"},
            "air": {"pm2_5": pm25, "pm10": pm10, "us_aqi": aqi, "time": "2026-11-14T13:00"},
        }
    save(fires, conditions, "sample peak-smog week, 10-14 Nov 2026",
         "SAMPLE data shaped like a smog episode. Replace with --live before the final demo.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--live", action="store_true")
    g.add_argument("--sample", action="store_true")
    a = p.parse_args()
    make_live() if a.live else make_sample()
