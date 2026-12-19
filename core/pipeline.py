"""The functions the UI and AI call for results. Python calculates; AI explains."""

import pandas as pd

from config import settings
from config.cities import CITIES
from core.clustering import cluster_hotspots
from core.exposure import assess_hotspots, city_exposure
from core.hazard import aqi_level


def get_hotspots(fires: pd.DataFrame) -> pd.DataFrame:
    """Group raw detections once; shared by all cities."""
    return cluster_hotspots(fires)


def rank_hotspots(city_data, radius_km: float = settings.DEFAULT_RADIUS_KM,
                  hotspots: pd.DataFrame | None = None) -> pd.DataFrame:
    """Ranked table for the selected city: one row per hotspot within the radius,
    with distance, bearing, upwind flag, ETA, score, breakdown and rule action."""
    if hotspots is None:
        hotspots = get_hotspots(city_data.fires)
    return assess_hotspots(hotspots, city_data.city, city_data.wind or {}, city_data.air or {}, radius_km)


def rank_cities(all_conditions: dict, hotspots: pd.DataFrame,
                radius_km: float = settings.DEFAULT_RADIUS_KM, cities: list | None = None) -> pd.DataFrame:
    """City hazard ranking: one row per city, highest AQI first."""
    rows = []
    for city in cities or CITIES:
        cond = all_conditions.get(city["name"], {})
        wind, air = cond.get("wind", {}) or {}, cond.get("air", {}) or {}
        exp = city_exposure(city, hotspots, wind, air, radius_km)
        level = aqi_level(air.get("us_aqi"))
        eta = exp["min_eta_hours"]
        speed = wind.get("speed_kmh") or 0
        outlook = ""
        if eta is not None and eta <= settings.OUTLOOK_ETA_LIMIT_H and speed >= settings.CALM_WIND_KMH:
            outlook = f"Smoke may arrive in about {max(1, round(eta))} h"
        rows.append({
            "City": city["name"],
            "AQI": air.get("us_aqi"),
            "Level": level["level"],
            "hex": level["hex"],
            "PM2.5": air.get("pm2_5"),
            "Upwind hotspots": exp["upwind_count"],
            "Nearest smoke ETA (h)": None if eta is None else round(eta, 1),
            "Outlook": outlook,
        })
    df = pd.DataFrame(rows)
    df["_sort"] = df["AQI"].fillna(-1)
    return df.sort_values("_sort", ascending=False).drop(columns="_sort").reset_index(drop=True)


def hotspot_row(ranked: pd.DataFrame, hotspot_id: str) -> dict | None:
    """One hotspot from the ranked table as a plain dict."""
    if ranked is None or ranked.empty or hotspot_id is None:
        return None
    match = ranked[ranked["hotspot_id"] == hotspot_id]
    return None if match.empty else match.iloc[0].to_dict()
