"""Ask Open-Meteo about many places in small batches, retrying politely.

Streamlit Cloud shares its internet address with many apps, so Open-Meteo sometimes
answers "too many requests" (HTTP 429). Small batches plus a short wait usually work.
"""

import time

import requests

from config import settings

BATCH_SIZE = 10
RETRIES = 3


class OpenMeteoError(RuntimeError):
    pass


def _get(url: str, params: dict) -> list:
    last = None
    for attempt in range(RETRIES):
        try:
            resp = requests.get(url, params=params, timeout=settings.HTTP_TIMEOUT_S)
            if resp.status_code == 429 or resp.status_code >= 500:
                last = f"HTTP {resp.status_code}"
                try:
                    last += f": {resp.json().get('reason', '')}"
                except ValueError:
                    pass
                time.sleep(1 + 2 * attempt)
                continue
            if resp.status_code >= 400:
                try:
                    reason = resp.json().get("reason", "")
                except ValueError:
                    reason = resp.text[:100]
                raise OpenMeteoError(f"HTTP {resp.status_code}: {reason}")
            data = resp.json()
            return data if isinstance(data, list) else [data]
        except requests.RequestException as e:
            last = type(e).__name__
            time.sleep(1 + 2 * attempt)
    raise OpenMeteoError(f"Open-Meteo did not answer ({last})")


def get_many(url: str, cities: list, params: dict) -> list:
    """One result per city, in the same order, fetched BATCH_SIZE places at a time."""
    out = []
    for i in range(0, len(cities), BATCH_SIZE):
        chunk = cities[i:i + BATCH_SIZE]
        p = dict(params,
                 latitude=",".join(str(c["lat"]) for c in chunk),
                 longitude=",".join(str(c["lon"]) for c in chunk))
        out.extend(_get(url, p))
    return out
