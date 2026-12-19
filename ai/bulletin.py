"""Daily city bulletin: a short message for the department's WhatsApp group.

The AI writes only the overview sentences (no numbers allowed). CODE builds the
city list with every number and adds the fixed health guidance.
"""

import json
import re

from ai import prompts
from ai.client import AIUnavailable, ask, has_key
from config import settings
from config.hazard_levels import HAZARD_LEVELS

_DIGITS = re.compile(r"[0-9\u06F0-\u06F9\u0660-\u0669]")
FALLBACK_URDU = "پنجاب کے کئی شہروں میں فضائی معیار خراب ہے۔ شہروں کی تفصیل نیچے دی گئی ہے۔"


def _rows(city_ranking) -> list:
    out = []
    for r in city_ranking.to_dict("records"):
        eta = r.get("Nearest smoke ETA (h)")
        out.append({
            "city": r["City"],
            "aqi": None if r["AQI"] is None or r["AQI"] != r["AQI"] else int(r["AQI"]),
            "level": r["Level"],
            "fires_upwind": int(r["Upwind hotspots"]),
            "nearest_smoke_hours": None if eta is None or eta != eta else float(eta),
            "warning": r.get("Outlook") or "",
        })
    return out


def _city_lines(rows) -> list:
    """The worst cities, plus any city with a smoke warning, so the message stays short."""
    keep = [r for i, r in enumerate(rows) if i < settings.BULLETIN_MAX_CITIES or r["warning"]]
    lines = []
    for r in keep:
        aqi = "n/a" if r["aqi"] is None else r["aqi"]
        line = f"- {r['city']}: AQI {aqi}, {r['level']}"
        if r["warning"]:
            line += f". {r['warning']}"
        lines.append(line)
    if len(keep) < len(rows):
        lines.append(f"- ...and {len(rows) - len(keep)} more cities with lower AQI (see the app)")
    return lines


def _guidance(rows) -> str:
    """Fixed guidance for the worst level in the list."""
    levels = [b["level"] for b in HAZARD_LEVELS]
    worst = max((r["level"] for r in rows if r["level"] in levels), key=levels.index, default=None)
    if worst is None:
        return ""
    text = next(b["guidance"] for b in HAZARD_LEVELS if b["level"] == worst)
    return f"Guidance for {worst} areas: {text}"


def _template_summary(rows) -> str:
    bad = [r["city"] for r in rows if r["level"] in ("Very unhealthy", "Hazardous")]
    soon = [r["city"] for r in rows if r["warning"]]
    parts = []
    if rows:
        parts.append(f"Air is worst in {rows[0]['city']}.")
    if bad:
        more = f" and {len(bad) - 6} other cities" if len(bad) > 6 else ""
        parts.append(f"Very unhealthy or hazardous air in: {', '.join(bad[:6])}{more}.")
    parts.append(f"Smoke from possible fires may reach {', '.join(soon)} soon." if soon
                 else "No city is expected to get smoke from detected fires in the next few hours.")
    return " ".join(parts)


def generate_city_bulletin(city_ranking, data_time: str, demo_outputs: dict | None = None) -> dict:
    """Returns {"english", "urdu", "source"}: two ready-to-send messages."""
    rows = _rows(city_ranking)
    en, ur, source = None, None, "Template (no AI)"

    saved = (demo_outputs or {}).get("bulletin")
    if saved and saved.get("english_summary") and saved.get("urdu_summary"):
        en, ur, source = saved["english_summary"], saved["urdu_summary"], "Saved AI output (demo)"
    elif has_key():
        try:
            msg = ask([{"role": "system", "content": prompts.BULLETIN_SYSTEM},
                       {"role": "user", "content": json.dumps({"cities": rows})}], json_mode=True)
            parsed = json.loads(msg.content or "{}")
            a, b = str(parsed.get("english_summary", "")).strip(), str(parsed.get("urdu_summary", "")).strip()
            if a and b and not _DIGITS.search(a) and not _DIGITS.search(b):  # code checks: no invented numbers
                en, ur, source = a, b, "AI (Groq)"
        except (AIUnavailable, json.JSONDecodeError):
            pass
    if en is None:
        en, ur = _template_summary(rows), FALLBACK_URDU

    lines = _city_lines(rows)
    guidance = _guidance(rows)
    footer = ("Rough estimates from satellite fire data (NASA FIRMS) and air/wind data (Open-Meteo); "
              "possible fires need verification.")
    english = "\n".join([f"SmogSentinel daily bulletin ({data_time})", "", en, "",
                         "Cities, worst air first:", *lines, "", guidance, "", footer]).strip()
    urdu = "\n".join([f"اسموگ سینٹینل روزانہ بلیٹن ({data_time})", "", ur, "",
                      "شہر (سب سے خراب پہلے):", *lines, "", guidance]).strip()
    return {"english": english, "urdu": urdu, "source": source}
