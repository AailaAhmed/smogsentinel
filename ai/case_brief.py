"""Case brief for one hotspot: summary, 3-point checklist and Urdu dispatch.

The AI writes the sentences; CODE inserts the facts (map link, score, ETA,
action) into the final dispatch message, so numbers can never be invented.
"""

import json

from ai import prompts
from ai.client import AIUnavailable, ask, has_key
from ai.tools import conditions_summary, hotspot_details
from utils.formatting import fmt_eta, maps_link

FALLBACK_URDU = (
    "ممکنہ آگ کے مقام کی تصدیق کے لیے ٹیم روانہ کریں۔ "
    "موقع پر دھوئیں اور جلنے کے آثار کا جائزہ لیں اور فوری رپورٹ دیں۔"
)


def build_dispatch(urdu_message: str, hotspot: dict, action: str) -> str:
    """Urdu sentences from the AI + facts filled in by code."""
    return (
        f"{urdu_message.strip()}\n\n"
        f"📍 {maps_link(hotspot['lat'], hotspot['lon'])}\n"
        f"Priority score: {int(hotspot['score'])}/100\n"
        f"Smoke ETA: {fmt_eta(hotspot.get('eta_hours'))}\n"
        f"Action: {action}"
    )


def template_brief(hotspot: dict, city_name: str) -> dict:
    """Non-AI brief written by code, used when AI is unavailable."""
    up = "upwind of" if hotspot["upwind"] else "not upwind of"
    summary = (
        f"Detected hotspot {hotspot['hotspot_id']} is {hotspot['distance_km']:.0f} km from {city_name} and "
        f"{up} the city at the current wind. It was seen on {int(hotspot['days_seen'])} day(s) with "
        f"{int(hotspot['detections'])} detection(s) and a max FRP of {hotspot['max_frp']:.1f} MW. "
        f"Its estimated priority is {int(hotspot['score'])}/100. This is a possible fire and needs verification."
    )
    checklist = [
        "Check whether there is active burning or fresh burn marks at the location.",
        "Check whether smoke is visible and drifting towards the city.",
        "Check whether the source is crop residue, waste or another activity, and photograph it.",
    ]
    return {"summary": summary, "checklist": checklist, "urdu_message": FALLBACK_URDU,
            "source": "Template (no AI)"}


def _valid(brief) -> bool:
    return (isinstance(brief, dict) and isinstance(brief.get("summary"), str) and brief["summary"].strip()
            and isinstance(brief.get("checklist"), list) and len(brief["checklist"]) == 3
            and isinstance(brief.get("urdu_message"), str) and brief["urdu_message"].strip())


def generate_case_brief(hotspot: dict, city_data, action: str | None = None,
                        demo_outputs: dict | None = None) -> dict:
    """Returns {"summary", "checklist", "urdu_message", "dispatch", "source"}."""
    action = action or hotspot["rule_action"]
    city_name = city_data.city["name"]
    brief = None

    if city_data.is_demo and demo_outputs:
        saved = demo_outputs.get("briefs", {}).get(hotspot["hotspot_id"])
        if _valid(saved):
            brief = dict(saved, source="Saved AI output (demo)")

    if brief is None and has_key():
        facts = {"hotspot": hotspot_details(hotspot), "city_conditions": conditions_summary(city_data),
                 "suggested_action": action}
        try:
            msg = ask([
                {"role": "system", "content": prompts.BRIEF_SYSTEM},
                {"role": "user", "content": json.dumps(facts)},
            ], json_mode=True)
            parsed = json.loads(msg.content or "{}")
            if _valid(parsed):
                brief = {"summary": parsed["summary"].strip(),
                         "checklist": [str(x).strip() for x in parsed["checklist"]],
                         "urdu_message": parsed["urdu_message"].strip(), "source": "AI (Groq)"}
        except (AIUnavailable, json.JSONDecodeError):
            brief = None

    if brief is None:
        brief = template_brief(hotspot, city_name)
    brief["dispatch"] = build_dispatch(brief["urdu_message"], hotspot, action)
    return brief
