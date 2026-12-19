"""Which hotspots are upwind of a city, and which cities are downwind of a hotspot.

This is ESTIMATED EXPOSURE: it shows direction only. It is not a smoke dispersion model.
"""

import pandas as pd

from config import settings
from core.eta import smoke_eta_hours
from core.geo import angle_diff_deg, bearing_deg, haversine_km
from core.scoring import score_hotspot
from core.triage_rules import rule_based_action


def assess_hotspots(hotspots: pd.DataFrame, city: dict, wind: dict, air: dict, radius_km: float) -> pd.DataFrame:
    """For one city: distance, bearing, upwind flag, ETA, score, breakdown and rule
    action for every hotspot within radius_km. Sorted by score, highest first."""
    cols = ["distance_km", "bearing_deg", "angle_diff", "upwind", "eta_hours", "score", "breakdown", "rule_action"]
    if hotspots is None or hotspots.empty:
        return pd.DataFrame(columns=list(getattr(hotspots, "columns", [])) + cols)

    wind_from = wind.get("direction_from_deg")
    speed = wind.get("speed_kmh")
    conditions = {"pm2_5": air.get("pm2_5"), "radius_km": radius_km}

    rows = []
    for h in hotspots.to_dict("records"):
        dist = haversine_km(city["lat"], city["lon"], h["lat"], h["lon"])
        if dist > radius_km:
            continue
        bearing = bearing_deg(city["lat"], city["lon"], h["lat"], h["lon"])
        diff = angle_diff_deg(bearing, wind_from) if wind_from is not None else 180.0
        upwind = wind_from is not None and diff <= settings.UPWIND_HALF_ANGLE_DEG
        h.update(distance_km=dist, bearing_deg=bearing, angle_diff=diff, upwind=bool(upwind))
        h["eta_hours"] = smoke_eta_hours(dist, speed) if upwind else None
        h["score"], h["breakdown"] = score_hotspot(h, conditions)
        h["rule_action"] = rule_based_action(h)
        rows.append(h)

    if not rows:
        return pd.DataFrame(columns=list(hotspots.columns) + cols)
    df = pd.DataFrame(rows)
    return df.sort_values(["score", "max_frp"], ascending=False).reset_index(drop=True)


def city_exposure(city: dict, hotspots: pd.DataFrame, wind: dict, air: dict | None = None,
                  radius_km: float = settings.DEFAULT_RADIUS_KM) -> dict:
    """Upwind count, top upwind hotspot and shortest ETA for one city,
    using that city's own wind reading."""
    assessed = assess_hotspots(hotspots, city, wind or {}, air or {}, radius_km)
    up = assessed[assessed["upwind"]] if not assessed.empty else assessed
    if up.empty:
        return {"upwind_count": 0, "top_hotspot_id": None, "top_score": None, "min_eta_hours": None}
    etas = up["eta_hours"].dropna()
    return {
        "upwind_count": int(len(up)),
        "top_hotspot_id": up.iloc[0]["hotspot_id"],
        "top_score": int(up.iloc[0]["score"]),
        "min_eta_hours": float(etas.min()) if not etas.empty else None,
    }


def downwind_direction(wind_from_deg: float) -> float:
    """The way the wind carries smoke: wind-from + 180."""
    return (float(wind_from_deg) + 180) % 360


def downwind_cities(hotspot: dict, wind: dict, cities: list,
                    radius_km: float = settings.DEFAULT_RADIUS_KM,
                    half_angle_deg: float = settings.DOWNWIND_HALF_ANGLE_DEG) -> list:
    """Names of cities inside the downwind cone of one hotspot. Uses the selected
    city's wind as an estimate for the whole area."""
    if not wind or wind.get("direction_from_deg") is None:
        return []
    direction = downwind_direction(wind["direction_from_deg"])
    found = []
    for c in cities:
        dist = haversine_km(hotspot["lat"], hotspot["lon"], c["lat"], c["lon"])
        if dist > radius_km:
            continue
        b = bearing_deg(hotspot["lat"], hotspot["lon"], c["lat"], c["lon"])
        if angle_diff_deg(b, direction) <= half_angle_deg:
            found.append(c["name"])
    return found
