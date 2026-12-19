"""Priority score (0 to 100) with a factor-by-factor breakdown.

The weights and caps are our own estimates (settings.py), not an official standard.
"""

import math

from config import settings


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def _round_to_total(raw: dict, total: int) -> dict:
    """Round each factor to whole points so the parts add up exactly to total
    (largest-remainder method)."""
    floors = {k: math.floor(v) for k, v in raw.items()}
    left = total - sum(floors.values())
    order = sorted(raw, key=lambda k: raw[k] - floors[k], reverse=True)
    for k in order[:max(0, left)]:
        floors[k] += 1
    return floors


def score_hotspot(hotspot: dict, conditions: dict) -> tuple[int, dict]:
    """Return (score, breakdown).

    hotspot needs: max_frp, upwind, angle_diff, distance_km, detections, days_seen
    conditions needs: pm2_5, radius_km
    breakdown = {factor: points}; the points always add up to the score.
    """
    w = settings.SCORE_WEIGHTS
    radius = float(conditions.get("radius_km") or settings.DEFAULT_RADIUS_KM)
    pm = conditions.get("pm2_5")
    pm = 0.0 if pm is None else float(pm)

    norm = {
        "Fire intensity (FRP)": _clamp(float(hotspot.get("max_frp") or 0) / settings.FRP_CAP),
        "Upwind alignment": _clamp(1 - float(hotspot.get("angle_diff") or 0) / settings.UPWIND_HALF_ANGLE_DEG)
        if hotspot.get("upwind") else 0.0,
        "City PM2.5": _clamp((pm - settings.PM25_LOW) / (settings.PM25_HIGH - settings.PM25_LOW)),
        "Proximity": _clamp(1 - float(hotspot.get("distance_km") or 0) / radius),
        "Size and persistence": (
            _clamp(float(hotspot.get("detections") or 0) / settings.DETECTIONS_CAP)
            + _clamp(float(hotspot.get("days_seen") or 0) / settings.DAYS_CAP)
        ) / 2,
    }
    raw = {k: w[k] * norm[k] for k in w}
    score = int(round(sum(raw.values())))
    score = max(0, min(100, score))
    return score, _round_to_total(raw, score)
