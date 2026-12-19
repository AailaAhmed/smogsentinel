"""Rough smoke ETA: distance / wind speed. Assumes constant wind and a straight path."""

from config import settings


def smoke_eta_hours(distance_km, wind_speed_kmh):
    """Hours for smoke to travel distance_km, or None if wind is too weak."""
    if wind_speed_kmh is None or distance_km is None:
        return None
    if float(wind_speed_kmh) < settings.CALM_WIND_KMH:
        return None
    return float(distance_km) / float(wind_speed_kmh)
