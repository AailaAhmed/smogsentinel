"""Open-Meteo forecast client: current wind at 10 m.

wind_direction_10m is the direction the wind blows FROM, in degrees.
Wind speed is in km/h (Open-Meteo default).
"""

import requests

from config import settings

_VARS = "wind_speed_10m,wind_direction_10m"


def _parse(item: dict) -> dict:
    cur = item.get("current", {})
    return {
        "speed_kmh": cur.get("wind_speed_10m"),
        "direction_from_deg": cur.get("wind_direction_10m"),
        "time": cur.get("time"),
    }


def fetch_wind(lat: float, lon: float) -> dict:
    """Return {speed_kmh, direction_from_deg, time} for one place."""
    resp = requests.get(
        settings.OPEN_METEO_FORECAST_URL,
        params={"latitude": lat, "longitude": lon, "current": _VARS, "timezone": "auto"},
        timeout=settings.HTTP_TIMEOUT_S,
    )
    resp.raise_for_status()
    return _parse(resp.json())


def fetch_wind_many(cities: list) -> dict:
    """Wind for all cities in ONE request (comma-separated coordinates).

    Returns {city_name: wind_dict}.
    """
    resp = requests.get(
        settings.OPEN_METEO_FORECAST_URL,
        params={
            "latitude": ",".join(str(c["lat"]) for c in cities),
            "longitude": ",".join(str(c["lon"]) for c in cities),
            "current": _VARS,
            "timezone": "auto",
        },
        timeout=settings.HTTP_TIMEOUT_S,
    )
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, dict):  # a single location comes back as one object
        data = [data]
    return {c["name"]: _parse(item) for c, item in zip(cities, data)}
