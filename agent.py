"""Auto-triage agent: the AI inspects the top hotspots with tools and picks one
allowed action for each. Code checks the answer; anything invalid falls back
to the rule-based action."""

import json
import re

from ai import prompts
from ai.client import AIUnavailable, ask, has_key
from ai.tools import TOOL_SCHEMAS, run_tool
from config import settings


def rule_based_decisions(ranked, top_n: int) -> list:
    return [
        {"hotspot_id": h["hotspot_id"], "action": h["rule_action"],
         "reason": "Rule-based: chosen by the fixed triage rules.", "source": "rule-based"}
        for h in ranked.head(top_n).to_dict("records")
    ]


def _parse_json(text: str):
    if not text:
        return None
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def validate_decisions(raw, ranked, top_n: int) -> list:
    """Keep only valid AI decisions for the top hotspots; fill the rest from the rules."""
    fallback = {d["hotspot_id"]: d for d in rule_based_decisions(ranked, top_n)}
    ai_items = raw.get("decisions", []) if isinstance(raw, dict) else []
    good = {}
    for d in ai_items:
        if not isinstance(d, dict):
            continue
        hid, action = str(d.get("hotspot_id", "")), d.get("action")
        if hid in fallback and action in settings.ALLOWED_ACTIONS and hid not in good:
            reason = str(d.get("reason", "")).strip()[:400] or "No reason given."
            good[hid] = {"hotspot_id": hid, "action": action, "reason": reason, "source": "AI agent"}
    return [good.get(hid, fallback[hid]) for hid in fallback]


def auto_triage(city_data, ranked, top_n: int = settings.AGENT_TOP_N, city_ranking=None,
                demo_outputs: dict | None = None) -> dict:
    """Returns {"decisions": [...], "steps": [...], "source": str}."""
    if ranked is None or ranked.empty:
        return {"decisions": [], "steps": [], "source": "no hotspots"}

    # Demo mode: use saved agent output when it matches the current hotspots.
    if city_data.is_demo and demo_outputs:
        saved = demo_outputs.get("triage", {}).get(city_data.city["name"])
        if saved:
            return {"decisions": validate_decisions(saved, ranked, top_n),
                    "steps": saved.get("steps", []), "source": "saved AI output (demo)"}

    if not has_key():
        return {"decisions": rule_based_decisions(ranked, top_n),
                "steps": [{"note": "No GROQ_API_KEY set: rule-based actions used."}], "source": "rule-based"}

    messages = [
        {"role": "system", "content": prompts.TRIAGE_SYSTEM},
        {"role": "user", "content": f"City: {city_data.city['name']}. Decide actions for the top {top_n} hotspots."},
    ]
    steps = []
    try:
        for _ in range(settings.AGENT_MAX_ROUNDS):
            msg = ask(messages, tools=TOOL_SCHEMAS)
            if msg.tool_calls:
                messages.append({
                    "role": "assistant", "content": msg.content or "",
                    "tool_calls": [{"id": tc.id, "type": "function",
                                    "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                                   for tc in msg.tool_calls],
                })
                for tc in msg.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    result = run_tool(tc.function.name, args, city_data, ranked, city_ranking)
                    steps.append({"tool": tc.function.name, "args": args, "result": result})
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})
                continue
            parsed = _parse_json(msg.content)
            steps.append({"final_answer": msg.content})
            if parsed is None:
                break
            return {"decisions": validate_decisions(parsed, ranked, top_n), "steps": steps, "source": "AI agent"}
        steps.append({"note": "Agent did not return valid JSON in time: rule-based actions used."})
    except AIUnavailable as e:
        steps.append({"note": f"AI unavailable ({e}): rule-based actions used."})
    return {"decisions": rule_based_decisions(ranked, top_n), "steps": steps, "source": "rule-based"}
