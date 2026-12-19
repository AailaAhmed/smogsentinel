"""Tools the agent can call. They only read data already built in the session;
they never call outside APIs, which keeps the agent fast and within rate limits."""

import json

from core.hazard import aqi_level
from core.pipeline import hotspot_row
from utils.formatting import compass


def _r(x, d=1):
    return None if x is None or x != x else round(float(x), d)


def compact_hotspot(h: dict) -> dict:
    return {
        "hotspot_id": h["hotspot_id"],
        "score": int(h["score"]),
        "distance_km": _r(h["distance_km"], 0),
        "upwind": bool(h["upwind"]),
        "eta_hours": _r(h.get("eta_hours")),
        "max_frp": _r(h["max_frp"]),
        "days_seen": int(h["days_seen"]),
    }


def hotspot_details(h: dict) -> dict:
    d = compact_hotspot(h)
    d.update({
        "lat": _r(h["lat"], 4),
        "lon": _r(h["lon"], 4),
        "bearing_from_city_deg": _r(h["bearing_deg"], 0),
        "direction_from_city": compass(h["bearing_deg"]),
        "angle_from_wind_deg": _r(h["angle_diff"], 0),
        "detections": int(h["detections"]),
        "total_frp": _r(h["total_frp"]),
        "first_seen": h["first_seen"],
        "last_seen": h["last_seen"],
        "best_confidence": h["best_confidence"],
        "score_breakdown": h["breakdown"],
        "rule_action": h["rule_action"],
    })
    return d


def conditions_summary(city_data) -> dict:
    air, wind = city_data.air or {}, city_data.wind or {}
    level = aqi_level(air.get("us_aqi"))
    return {
        "city": city_data.city["name"],
        "pm2_5": _r(air.get("pm2_5")),
        "pm10": _r(air.get("pm10")),
        "us_aqi": air.get("us_aqi"),
        "hazard_level": level["level"],
        "fixed_health_guidance": level["guidance"],
        "wind_speed_kmh": _r(wind.get("speed_kmh")),
        "wind_from_deg": wind.get("direction_from_deg"),
        "data_source": city_data.source_label,
    }


TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_city_conditions",
        "description": "Wind and air quality for the selected city.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "get_ranked_hotspots",
        "description": "Compact table of the top hotspots with score and ETA, highest score first.",
        "parameters": {"type": "object", "properties": {
            "top_n": {"type": "integer", "description": "How many hotspots (1-10)."}}, "required": ["top_n"]}}},
    {"type": "function", "function": {
        "name": "get_hotspot_details",
        "description": "Full details for one hotspot: score breakdown, days seen, FRP, location.",
        "parameters": {"type": "object", "properties": {
            "hotspot_id": {"type": "string"}}, "required": ["hotspot_id"]}}},
    {"type": "function", "function": {
        "name": "get_rule_suggestion",
        "description": "The action suggested by the department's fixed triage rules for one hotspot.",
        "parameters": {"type": "object", "properties": {
            "hotspot_id": {"type": "string"}}, "required": ["hotspot_id"]}}},
    {"type": "function", "function": {
        "name": "get_city_hazard_ranking",
        "description": "City hazard table: AQI, level, upwind hotspots, nearest smoke ETA for every listed city.",
        "parameters": {"type": "object", "properties": {}}}},
]


def run_tool(name: str, args: dict, city_data, ranked, city_ranking) -> dict:
    """Run one tool and return a JSON-serialisable result."""
    if name == "get_city_conditions":
        return conditions_summary(city_data)
    if name == "get_ranked_hotspots":
        n = max(1, min(10, int(args.get("top_n", 3) or 3)))
        return {"hotspots": [compact_hotspot(h) for h in ranked.head(n).to_dict("records")]}
    if name in ("get_hotspot_details", "get_rule_suggestion"):
        h = hotspot_row(ranked, str(args.get("hotspot_id", "")))
        if h is None:
            return {"error": "Unknown hotspot_id"}
        if name == "get_rule_suggestion":
            return {"hotspot_id": h["hotspot_id"], "rule_action": h["rule_action"]}
        return hotspot_details(h)
    if name == "get_city_hazard_ranking":
        if city_ranking is None:
            return {"error": "City ranking not available"}
        table = city_ranking.drop(columns=["hex"], errors="ignore")
        return {"cities": json.loads(table.to_json(orient="records"))}
    return {"error": f"Unknown tool {name}"}
