"""Find a place by name with the free Open-Meteo geocoding API (no key needed)."""

import requests

from config import settings


def find_place(name: str) -> dict | None:
    """Return {"name", "lat", "lon", "region"} for the best match in Pakistan, or None."""
    name = (name or "").strip()
    if len(name) < 2:
        return None
    resp = requests.get(
        settings.OPEN_METEO_GEOCODE_URL,
        params={"name": name, "count": 10, "language": "en", "format": "json", "countryCode": "PK"},
        timeout=settings.HTTP_TIMEOUT_S,
    )
    resp.raise_for_status()
    results = [r for r in resp.json().get("results", []) if r.get("country_code") == "PK"]
    if not results:
        return None
    # Prefer places in Punjab or Islamabad, then the most populated match
    results.sort(key=lambda r: (r.get("admin1") not in ("Punjab", "Islamabad"), -(r.get("population") or 0)))
    best = results[0]
    return {"name": best["name"], "lat": round(best["latitude"], 4), "lon": round(best["longitude"], 4),
            "region": best.get("admin1", "")}
