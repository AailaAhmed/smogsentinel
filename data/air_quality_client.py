"""Open-Meteo air-quality client: PM2.5, PM10 and US AQI.

Open-Meteo air quality is model-based and coarse, not a ground sensor.
"""

import requests

from config import settings

_VARS = "pm2_5,pm10,us_aqi"


def _parse(item: dict) -> dict:
    cur = item.get("current", {})
    return {
        "pm2_5": cur.get("pm2_5"),
        "pm10": cur.get("pm10"),
        "us_aqi": cur.get("us_aqi"),
        "time": cur.get("time"),
    }


def fetch_air_quality(lat: float, lon: float) -> dict:
    """Return {pm2_5, pm10, us_aqi, time} for one place."""
    resp = requests.get(
        settings.OPEN_METEO_AIR_URL,
        params={"latitude": lat, "longitude": lon, "current": _VARS, "timezone": "auto"},
        timeout=settings.HTTP_TIMEOUT_S,
    )
    resp.raise_for_status()
    return _parse(resp.json())


def fetch_air_quality_many(cities: list) -> dict:
    """Air readings for all cities in ONE request. Returns {city_name: air_dict}."""
    resp = requests.get(
        settings.OPEN_METEO_AIR_URL,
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
    if isinstance(data, dict):
        data = [data]
    return {c["name"]: _parse(item) for c, item in zip(cities, data)}
