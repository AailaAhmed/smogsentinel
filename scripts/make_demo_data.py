"""Create the demo files in data/demo/. Run from the project root folder.

    python scripts/make_demo_data.py --history 2026-11-14   # REAL past week ending on that date (recommended)
    python scripts/make_demo_data.py --live                 # REAL data from right now
    python scripts/make_demo_data.py --sample               # made-up SAMPLE week (no internet needed)

--history and --live need FIRMS_MAP_KEY in .streamlit/secrets.toml.
--history downloads, for every built-in city:
  * NASA FIRMS fire detections for the 5 days ending on the date you give
  * Open-Meteo hourly air quality and wind for the same days
and saves the readings from the hour when Lahore's air was worst on the last day.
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


def save(fires: pd.DataFrame, conditions: dict, captured_at: str, note: str, is_real: bool) -> None:
    DEMO.mkdir(parents=True, exist_ok=True)
    fires.to_csv(DEMO / "demo_fires.csv", index=False)
    with open(DEMO / "demo_city_air.json", "w", encoding="utf-8") as f:
        json.dump({"captured_at": captured_at, "cities": conditions}, f, indent=2)
    with open(DEMO / "demo_conditions.json", "w", encoding="utf-8") as f:
        json.dump({"captured_at": captured_at, "note": note, "is_real": is_real, "fire_rows": int(len(fires)),
                   "fetch_bbox": settings.FETCH_BBOX}, f, indent=2)
    # Saved AI outputs belong to the old data, so start them fresh
    with open(DEMO / "demo_ai_outputs.json", "w", encoding="utf-8") as f:
        json.dump({"briefs": {}, "triage": {}}, f, indent=2)
    print(f"\nSaved {len(fires)} fire detections and readings for {len(conditions)} cities to {DEMO}")
    print(f"Banner will say: DEMO DATA: {captured_at}")


def _key() -> str:
    from utils.secrets import get_secret
    key = get_secret("FIRMS_MAP_KEY")
    if not key:
        sys.exit("FIRMS_MAP_KEY not found. Put it in .streamlit/secrets.toml first.")
    return key


def make_live() -> None:
    from data import air_quality_client, firms_client, weather_client

    fires = firms_client.fetch_fires(settings.FETCH_BBOX, settings.MAX_FIRMS_DAYS, _key())
    winds = weather_client.fetch_wind_many(CITIES)
    airs = air_quality_client.fetch_air_quality_many(CITIES)
    conditions = {c["name"]: {"wind": winds[c["name"]], "air": airs[c["name"]]} for c in CITIES}
    now = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    save(fires, conditions, f"real data saved {now} (NASA FIRMS, Open-Meteo)",
         "Real data saved from NASA FIRMS and Open-Meteo.", True)


def make_history(end: str, days: int) -> None:
    from data import air_quality_client, firms_client, weather_client

    end_d = date.fromisoformat(end)
    start_d = end_d - timedelta(days=days - 1)
    start, end = start_d.isoformat(), end_d.isoformat()
    print(f"Downloading real data for {start} to {end} ...")

    key = _key()
    source = settings.FIRMS_SOURCE
    try:
        fires = firms_client.fetch_fires(settings.FETCH_BBOX, days, key, date=start)
    except RuntimeError as e:
        print(f"  {source}: {e}")
        fires = pd.DataFrame()
    if fires.empty:
        print(f"  {source}: no detections returned; trying the archive ({settings.FIRMS_ARCHIVE_SOURCE}) ...")
        fires = firms_client.fetch_fires(settings.FETCH_BBOX, days, key, date=start,
                                         source=settings.FIRMS_ARCHIVE_SOURCE)
        source = settings.FIRMS_ARCHIVE_SOURCE
    if fires.empty:
        sys.exit("NASA returned no fire detections for those dates. Try another week, e.g. --history 2026-11-07")
    print(f"  Fires: {len(fires)} detections from {source}, dates {fires.acq_date.min()} to {fires.acq_date.max()}")

    airs = air_quality_client.fetch_air_history_many(CITIES, start, end)
    winds = weather_client.fetch_wind_history_many(CITIES, start, end)
    print(f"  Air and wind: hourly readings for {len(airs)} cities")

    # The hour on the last day when Lahore's air was worst
    lahore = [r for r in airs.get("Lahore", []) if r["time"].startswith(end) and r["us_aqi"] is not None]
    if not lahore:
        sys.exit("No air-quality readings for Lahore on the last day. Try another date.")
    peak_time = max(lahore, key=lambda r: r["us_aqi"])["time"]
    print(f"  Using readings from {peak_time} (Lahore's worst hour on {end}, AQI "
          f"{max(r['us_aqi'] for r in lahore):.0f})")

    conditions = {}
    for c in CITIES:
        a = next((r for r in airs.get(c["name"], []) if r["time"] == peak_time), {})
        w = next((r for r in winds.get(c["name"], []) if r["time"] == peak_time), {})
        conditions[c["name"]] = {
            "wind": {"speed_kmh": w.get("speed_kmh"), "direction_from_deg": w.get("direction_from_deg"),
                     "time": peak_time},
            "air": {"pm2_5": a.get("pm2_5"), "pm10": a.get("pm10"), "us_aqi": a.get("us_aqi"), "time": peak_time},
        }
    label = (f"real data from {start_d:%d %b} to {end_d:%d %b %Y}, readings at "
             f"{peak_time.replace('T', ' ')} PKT (NASA FIRMS, Open-Meteo)")
    save(fires, conditions, label, "Real past data from NASA FIRMS and Open-Meteo.", True)


# ---------- made-up sample (fallback only) ----------

# (lat, lon, days active, typical FRP in MW, detections per day)
SAMPLE_CLUSTERS = [
    (31.58, 74.98, 4, 38, 4), (31.42, 74.62, 1, 30, 3), (31.30, 74.70, 3, 16, 2), (30.66, 74.74, 1, 36, 2),
    (31.06, 74.26, 1, 8, 1), (31.76, 73.96, 2, 12, 2), (30.86, 73.46, 1, 22, 2), (31.96, 74.06, 1, 6, 1),
    (32.26, 74.30, 3, 14, 2), (31.30, 73.00, 1, 18, 2), (30.70, 73.26, 2, 11, 1), (30.26, 71.66, 2, 15, 2),
    (30.90, 75.86, 5, 30, 5), (30.40, 75.30, 4, 26, 4), (29.96, 76.50, 3, 33, 3), (31.10, 75.40, 4, 28, 3),
    (32.56, 74.70, 1, 9, 1), (33.40, 73.20, 1, 5, 1),
]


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
                    "acq_date": day.isoformat(), "acq_time": rng.choice(["0812", "0830", "2018", "2036"]),
                    "frp": round(max(1.0, rng.normal(frp, frp * 0.25)), 2),
                    "confidence": rng.choice(["n", "n", "h", "l"]), "satellite": "N", "daynight": "D",
                })
    conditions = {}
    for c in CITIES:
        # worse air towards the Lahore border region, lighter in the north and south-west
        dist = ((c["lat"] - 31.4) ** 2 + (c["lon"] - 74.4) ** 2) ** 0.5
        pm25 = float(max(60, round(290 - dist * 75 + rng.normal(0, 10))))
        aqi = int(min(400, round(pm25 * 1.3 + 15)))
        conditions[c["name"]] = {
            "wind": {"speed_kmh": int(rng.integers(5, 11)), "direction_from_deg": int(rng.integers(95, 135)),
                     "time": "2026-11-14T13:00"},
            "air": {"pm2_5": pm25, "pm10": round(pm25 * 1.2), "us_aqi": aqi, "time": "2026-11-14T13:00"},
        }
    save(pd.DataFrame(rows), conditions, "SAMPLE data (made up for testing, not real readings)",
         "Made-up sample. Replace with --history before presenting.", False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Create SmogSentinel demo data")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--history", metavar="END_DATE", help="last day of a past week, e.g. 2026-11-14")
    g.add_argument("--live", action="store_true")
    g.add_argument("--sample", action="store_true")
    p.add_argument("--days", type=int, default=settings.MAX_FIRMS_DAYS, help="1 to 5 (default 5)")
    a = p.parse_args()
    if a.history:
        make_history(a.history, max(1, min(a.days, settings.MAX_FIRMS_DAYS)))
    elif a.live:
        make_live()
    else:
        make_sample()
