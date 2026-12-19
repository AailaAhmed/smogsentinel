"""Merge nearby satellite detections into hotspots."""

import pandas as pd

from config import settings

HOTSPOT_COLUMNS = [
    "hotspot_id", "lat", "lon", "detections", "max_frp", "total_frp",
    "days_seen", "first_seen", "last_seen", "best_confidence",
]

_CONF_RANK = {"l": 1, "low": 1, "n": 2, "nominal": 2, "h": 3, "high": 3}
_RANK_LABEL = {1: "low", 2: "nominal", 3: "high"}


def _confidence_rank(value) -> int:
    """VIIRS uses l/n/h, MODIS uses 0-100. Turn both into 1/2/3."""
    if isinstance(value, str) and value.strip().lower() in _CONF_RANK:
        return _CONF_RANK[value.strip().lower()]
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 1
    return 1 if v < 30 else (2 if v < 80 else 3)


def cluster_hotspots(fires_df: pd.DataFrame, grid_deg: float = settings.GRID_DEG) -> pd.DataFrame:
    """One row per hotspot. hotspot_id is the rounded lat/lon as text, so it stays
    the same between refreshes and case status is not lost."""
    if fires_df is None or fires_df.empty:
        return pd.DataFrame(columns=HOTSPOT_COLUMNS)

    df = fires_df.copy()
    df["cell_lat"] = (df["lat"] / grid_deg).round() * grid_deg
    df["cell_lon"] = (df["lon"] / grid_deg).round() * grid_deg
    df["conf_rank"] = df["confidence"].map(_confidence_rank)
    df["seen_at"] = df["acq_date"].astype(str) + " " + df["acq_time"].astype(str).str.zfill(4)

    g = df.groupby(["cell_lat", "cell_lon"])
    out = g.agg(
        lat=("lat", "mean"),
        lon=("lon", "mean"),
        detections=("lat", "size"),
        max_frp=("frp", "max"),
        total_frp=("frp", "sum"),
        days_seen=("acq_date", "nunique"),
        first_seen=("seen_at", "min"),
        last_seen=("seen_at", "max"),
        conf_rank=("conf_rank", "max"),
    ).reset_index()
    out["hotspot_id"] = out.apply(lambda r: f"{r.cell_lat:.2f}_{r.cell_lon:.2f}", axis=1)
    out["best_confidence"] = out["conf_rank"].map(_RANK_LABEL)
    return out[HOTSPOT_COLUMNS].reset_index(drop=True)
