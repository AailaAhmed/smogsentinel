import pandas as pd

from config import settings
from config.hazard_levels import HAZARD_LEVELS
from core.exposure import downwind_cities, downwind_direction
from core.hazard import aqi_level
from core.pipeline import rank_cities


def test_aqi_bands():
    assert aqi_level(50)["level"] == "Good"
    assert aqi_level(51)["level"] == "Moderate"
    assert aqi_level(150)["level"] == "Unhealthy for sensitive groups"
    assert aqi_level(301)["level"] == "Hazardous"
    assert aqi_level(None)["level"] == "No data"


def test_guidance_comes_from_config():
    texts = {b["guidance"] for b in HAZARD_LEVELS}
    for aqi in (10, 75, 120, 180, 250, 400):
        assert aqi_level(aqi)["guidance"] in texts


def test_downwind_direction():
    assert downwind_direction(270) == 90
    assert downwind_direction(90) == 270


def test_downwind_cities_east_of_hotspot():
    cities = [{"name": "East", "lat": 31.0, "lon": 74.5}, {"name": "West", "lat": 31.0, "lon": 73.5}]
    hotspot = {"lat": 31.0, "lon": 74.0}
    assert downwind_cities(hotspot, {"direction_from_deg": 270}, cities, 200) == ["East"]


def test_city_ranking_sorted_and_outlook():
    # one hotspot 30 km east of Lahore, wind from the east at 10 km/h -> ETA about 3 h
    hotspots = pd.DataFrame([{"hotspot_id": "x", "lat": 31.52, "lon": 74.67, "detections": 3, "max_frp": 30,
                              "total_frp": 60, "days_seen": 1, "first_seen": "a", "last_seen": "b",
                              "best_confidence": "high"}])
    conds = {"Lahore": {"wind": {"speed_kmh": 10, "direction_from_deg": 90}, "air": {"us_aqi": 300, "pm2_5": 200}},
             "Multan": {"wind": {"speed_kmh": 10, "direction_from_deg": 90}, "air": {"us_aqi": 400, "pm2_5": 250}}}
    df = rank_cities(conds, hotspots, settings.DEFAULT_RADIUS_KM)
    assert df.iloc[0]["City"] == "Multan"
    lahore = df[df.City == "Lahore"].iloc[0]
    assert lahore["Upwind hotspots"] == 1 and lahore["Outlook"].startswith("Smoke may arrive")
    assert df[df.City == "Multan"].iloc[0]["Outlook"] == ""
