"""Rule-based triage. Checked in order; the first match wins.
This is also the fallback whenever the AI agent fails or answers badly."""

from config import settings
from core.geo import in_bbox


def rule_based_action(hotspot: dict) -> str:
    if not in_bbox(hotspot["lat"], hotspot["lon"], settings.STUDY_BBOX):
        return settings.ACTION_REGIONAL
    if int(hotspot.get("days_seen") or 0) >= 2:
        return settings.ACTION_INSPECT
    if hotspot.get("upwind") and float(hotspot.get("max_frp") or 0) >= settings.URGENT_FRP_THRESHOLD:
        return settings.ACTION_URGENT
    return settings.ACTION_MONITOR
