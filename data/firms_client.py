"""NASA FIRMS client: satellite fire detections for a bounding box."""

import io

import pandas as pd
import requests

from config import settings

# FIRMS column name -> our column name. Checked against a real VIIRS CSV;
# MODIS uses "brightness" instead of "bright_ti4" but the columns we keep are the same.
RENAME = {
    "latitude": "lat",
    "longitude": "lon",
    "acq_date": "acq_date",
    "acq_time": "acq_time",
    "frp": "frp",
    "confidence": "confidence",
    "satellite": "satellite",
    "daynight": "daynight",
}
COLUMNS = list(RENAME.values())


def empty_fires() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


def fetch_fires(bbox: tuple, days: int, map_key: str, date: str | None = None,
                source: str | None = None) -> pd.DataFrame:
    """Return recent fire detections with our column names.

    bbox = (west, south, east, north). Raises on network or key errors so the
    loader can fall back to demo data.
    date = "YYYY-MM-DD" to get past data: FIRMS returns DATE to DATE + (days - 1).
    """
    if not map_key:
        raise RuntimeError("FIRMS_MAP_KEY is missing")
    days = max(1, min(int(days), settings.MAX_FIRMS_DAYS))
    url = settings.FIRMS_URL.format(
        key=map_key,
        source=source or settings.FIRMS_SOURCE,
        bbox=",".join(str(v) for v in bbox),
        days=days,
    )
    if date:
        url += f"/{date}"
    resp = requests.get(url, timeout=settings.HTTP_TIMEOUT_S)
    resp.raise_for_status()
    text = resp.text.strip()
    if not text or text.lower().startswith(("invalid", "error")):
        raise RuntimeError(f"FIRMS error: {text[:120]}")
    df = pd.read_csv(io.StringIO(text))
    if df.empty:
        return empty_fires()
    missing = [c for c in RENAME if c not in df.columns]
    if missing:
        raise RuntimeError(f"FIRMS columns missing: {missing}")
    df = df.rename(columns=RENAME)[COLUMNS]
    df["acq_date"] = df["acq_date"].astype(str)
    df["acq_time"] = df["acq_time"].astype(str).str.zfill(4)
    df["frp"] = pd.to_numeric(df["frp"], errors="coerce").fillna(0.0)
    return df.reset_index(drop=True)
