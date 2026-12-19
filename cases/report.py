"""Downloadable Markdown report for one case."""

from config import settings
from core.hazard import aqi_level
from utils.formatting import fmt_eta, fmt_num, maps_link, wind_text


def build_report(case: dict, hotspot: dict, conditions: dict) -> str:
    """conditions: {"city", "wind", "air", "source_label", "fetched_at", "radius_km"}"""
    city = conditions.get("city", {})
    wind = conditions.get("wind", {}) or {}
    air = conditions.get("air", {}) or {}
    level = aqi_level(air.get("us_aqi"))
    brief = case.get("brief") or {}

    lines = [
        f"# SmogSentinel case report: hotspot {hotspot['hotspot_id']}",
        "",
        f"- **City:** {city.get('name', '?')}",
        f"- **Case status:** {case.get('status')} (updated {case.get('updated_at')})",
        f"- **Data:** {conditions.get('source_label', '?')}, {conditions.get('fetched_at', '?')}",
        "",
        "## Detected hotspot (possible fire, needs verification)",
        "",
        f"- Location: {hotspot['lat']:.4f}, {hotspot['lon']:.4f} ({maps_link(hotspot['lat'], hotspot['lon'])})",
        f"- Distance from city: {hotspot['distance_km']:.0f} km, bearing {hotspot['bearing_deg']:.0f}°",
        f"- Upwind of city: {'Yes' if hotspot['upwind'] else 'No'}",
        f"- Detections: {int(hotspot['detections'])} over {int(hotspot['days_seen'])} day(s); "
        f"first seen {hotspot['first_seen']}, last seen {hotspot['last_seen']}",
        f"- Max FRP: {hotspot['max_frp']:.1f} MW; best confidence: {hotspot['best_confidence']}",
        f"- Rough smoke ETA: {fmt_eta(hotspot.get('eta_hours'))}",
        "",
        f"## Estimated priority: {int(hotspot['score'])} / 100",
        "",
        "| Factor | Points | Max |",
        "| --- | --- | --- |",
    ]
    for factor, pts in hotspot["breakdown"].items():
        lines.append(f"| {factor} | {pts} | {settings.SCORE_WEIGHTS[factor]} |")
    lines += [
        "",
        f"Suggested action (rules): **{hotspot['rule_action']}**",
        "",
        "## City conditions",
        "",
        f"- PM2.5: {fmt_num(air.get('pm2_5'))} µg/m³, PM10: {fmt_num(air.get('pm10'))} µg/m³",
        f"- US AQI: {fmt_num(air.get('us_aqi'))} ({level['level']})",
        f"- Health guidance (fixed text): {level['guidance']}",
        f"- Wind: {wind_text(wind.get('direction_from_deg'), wind.get('speed_kmh'))}",
    ]
    if brief:
        lines += ["", f"## Investigation brief ({settings.AI_LABEL})", "", brief.get("summary", ""), "",
                  "**Checklist**", ""]
        lines += [f"{i}. {item}" for i, item in enumerate(brief.get("checklist", []), 1)]
        if brief.get("dispatch"):
            lines += ["", "**Dispatch message**", "", brief["dispatch"]]
    lines += [
        "",
        "## Limits",
        "",
        "Satellite points are possible fire detections, not confirmed fires. Scores and ETAs are estimates "
        "that assume constant wind and a straight path. Air quality is model-based (Open-Meteo), not a ground "
        "sensor. Decisions about enforcement or public health need human verification.",
        "",
        "Weather and air-quality data by Open-Meteo.com. Fire data from NASA FIRMS.",
    ]
    return "\n".join(lines)
