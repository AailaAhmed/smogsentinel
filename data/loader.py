"""Single entry point for data. Returns the same objects in Live and Demo mode,
so everything after this file works the same way in both.

If a live call fails, it falls back to demo data and sets `warning` so the UI
can show a banner.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from config import settings
from config.cities import CITIES, get_city
from data import air_quality_client, firms_client, weather_client
from utils.secrets import get_secret

DEMO_DIR = Path(__file__).resolve().parent / "demo"


@dataclass
class CityData:
    city: dict                 # {"name", "lat", "lon"}
    fires: pd.DataFrame        # our column names (see firms_client.COLUMNS)
    wind: dict                 # {"speed_kmh", "direction_from_deg", "time"}
    air: dict                  # {"pm2_5", "pm10", "us_aqi", "time"}
    source_label: str          # "Live" or "Demo"
    fetched_at: str            # ISO time the data was read
    is_demo: bool = False
    warning: str | None = None
    extra: dict = field(default_factory=dict)


# ---------- demo files ----------

def _read_json(name: str) -> dict:
    with open(DEMO_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def demo_fires(days: int) -> pd.DataFrame:
    df = pd.read_csv(DEMO_DIR / "demo_fires.csv", dtype={"acq_date": str, "acq_time": str})
    dates = sorted(df["acq_date"].unique())
    keep = dates[-int(days):] if days else dates
    return df[df["acq_date"].isin(keep)].reset_index(drop=True)


def demo_city_conditions() -> dict:
    """{city_name: {"wind": {...}, "air": {...}}} from the saved peak-smog week."""
    return _read_json("demo_city_air.json")["cities"]


def demo_meta() -> dict:
    return _read_json("demo_conditions.json")


def demo_ai_outputs() -> dict:
    """Saved AI outputs for demo mode: {"briefs": {hotspot_id: brief}, "triage": {city: {...}}}."""
    try:
        return _read_json("demo_ai_outputs.json")
    except (FileNotFoundError, json.JSONDecodeError):
        return {"briefs": {}, "triage": {}}


# ---------- cached live fetches (about 10 minutes) ----------

@st.cache_data(ttl=settings.FETCH_CACHE_TTL_S, show_spinner="Fetching satellite fire data...")
def _live_fires(bbox: tuple, days: int, map_key: str) -> pd.DataFrame:
    return firms_client.fetch_fires(bbox, days, map_key)


def _city_key(cities: list) -> tuple:
    return tuple((c["name"], c["lat"], c["lon"]) for c in cities)


@st.cache_data(ttl=settings.FETCH_CACHE_TTL_S, show_spinner="Fetching wind and air quality...")
def _live_all_conditions(city_key: tuple) -> dict:
    cities = [{"name": n, "lat": a, "lon": b} for n, a, b in city_key]
    winds = weather_client.fetch_wind_many(cities)
    airs = air_quality_client.fetch_air_quality_many(cities)
    return {c["name"]: {"wind": winds[c["name"]], "air": airs[c["name"]]} for c in cities}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# ---------- public functions ----------

def load_all_city_conditions(mode: str, cities: list | None = None) -> tuple[dict, bool, str | None]:
    """Air and wind for every listed city. Returns (conditions, is_demo, warning)."""
    cities = cities or CITIES
    if mode == "Live":
        try:
            return _live_all_conditions(_city_key(cities)), False, None
        except Exception as e:  # network, rate limit, bad response
            return demo_city_conditions(), True, f"Live weather/air failed ({type(e).__name__}); showing demo data."
    return demo_city_conditions(), True, None


def load_city_data(city_name: str, mode: str, days: int, cities: list | None = None) -> CityData:
    """Fires + wind + air for one city, live or demo. `cities` = built-in plus any the user added."""
    cities = cities or CITIES
    city = get_city(city_name, cities)
    warnings = []
    is_demo = mode != "Live"

    fires = None
    if mode == "Live":
        try:
            fires = _live_fires(settings.FETCH_BBOX, int(days), get_secret("FIRMS_MAP_KEY") or "")
        except Exception as e:
            warnings.append(f"Live fire data failed ({type(e).__name__}: {str(e)[:80]}); showing demo data.")
            is_demo = True
    if fires is None:
        fires = demo_fires(days)

    conditions, cond_demo, cond_warning = load_all_city_conditions("Demo" if is_demo else mode, cities)
    if cond_warning:
        warnings.append(cond_warning)
    if cond_demo and not is_demo:
        is_demo = True
        fires = demo_fires(days)  # keep fires and weather from the same week
    cond = conditions.get(city_name, {"wind": {}, "air": {}})
    if city_name not in conditions:
        warnings.append(f"No saved demo readings for {city_name}. Switch to Live to see its air and wind.")

    fetched_at = demo_meta().get("captured_at", "saved week") if is_demo else _now()
    return CityData(
        city=city,
        fires=fires,
        wind=cond["wind"],
        air=cond["air"],
        source_label="Demo" if is_demo else "Live",
        fetched_at=fetched_at,
        is_demo=is_demo,
        warning=" ".join(warnings) or None,
        extra={"all_conditions": conditions},
    )
