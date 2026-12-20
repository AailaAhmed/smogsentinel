"""Auto-triage agent: the AI inspects the top hotspots with tools and picks one
allowed action for each. Code checks the answer; anything invalid falls back
to the rule-based action."""

import json
import re

from ai import prompts
from ai.client import AIUnavailable, ask, has_key
from ai.tools import TOOL_SCHEMAS, hotspot_details, run_tool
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


def _norm(text) -> str:
    return re.sub(r"[^a-z]+", " ", str(text or "").lower()).strip()


_ACTIONS = {_norm(a): a for a in settings.ALLOWED_ACTIONS}


def _match_action(action):
    """Accept small differences ('urgent verification.', 'schedule a ground inspection') but nothing
    outside the allowed list: every word of exactly one allowed action must appear in the answer."""
    key = _norm(action)
    if key in _ACTIONS:
        return _ACTIONS[key]
    words = set(key.split())
    hits = [a for k, a in _ACTIONS.items() if set(k.split()) <= words]
    return hits[0] if len(hits) == 1 else None


def validate_decisions(raw, ranked, top_n: int) -> list:
    """Keep only valid AI decisions for the top hotspots; fill the rest from the rules."""
    fallback = {d["hotspot_id"]: d for d in rule_based_decisions(ranked, top_n)}
    ai_items = raw.get("decisions", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
    good = {}
    for d in ai_items:
        if not isinstance(d, dict):
            continue
        hid = str(d.get("hotspot_id", "")).strip().replace(" ", "")
        action = _match_action(d.get("action"))
        if hid in fallback and action and hid not in good:
            reason = str(d.get("reason", "")).strip()[:400] or "No reason given."
            good[hid] = {"hotspot_id": hid, "action": action, "reason": reason, "source": "AI agent"}
    return [good.get(hid, fallback[hid]) for hid in fallback]


def _result(decisions, steps):
    n_ai = sum(d["source"] == "AI agent" for d in decisions)
    source = "AI agent" if n_ai == len(decisions) else ("AI agent + rules" if n_ai else "rule-based")
    return {"decisions": decisions, "steps": steps, "source": source}


def _direct_answer(city_data, ranked, top_n, steps):
    """Backup when tool calling fails: give the AI the data directly and ask for the JSON answer."""
    facts = {"city": city_data.city["name"],
             "hotspots": [hotspot_details(h) for h in ranked.head(top_n).to_dict("records")]}
    steps.append({"note": "Backup: gave the AI the top fires' data directly (no lookups)."})
    msg = ask([{"role": "system", "content": prompts.TRIAGE_SYSTEM},
               {"role": "user", "content": "Here is the data you would get from the tools:\n" + json.dumps(facts)
                + "\nReply with ONLY the JSON object."}], json_mode=True)
    steps.append({"final_answer": msg.content})
    return _parse_json(msg.content)


def auto_triage(city_data, ranked, top_n: int = settings.AGENT_TOP_N, city_ranking=None,
                demo_outputs: dict | None = None) -> dict:
    """Returns {"decisions": [...], "steps": [...], "source": str}."""
    if ranked is None or ranked.empty:
        return {"decisions": [], "steps": [], "source": "no hotspots"}

    # Demo mode: use saved agent output when it matches the current hotspots.
    if city_data.is_demo and demo_outputs:
        saved = demo_outputs.get("triage", {}).get(city_data.city["name"])
        if saved:
            out = _result(validate_decisions(saved, ranked, top_n), saved.get("steps", []))
            out["source"] = "saved AI output (demo)"
            return out

    if not has_key():
        return {"decisions": rule_based_decisions(ranked, top_n),
                "steps": [{"note": "No GROQ_API_KEY set: rule-based actions used."}], "source": "rule-based"}

    top_ids = ranked.head(top_n)["hotspot_id"].tolist()
    messages = [
        {"role": "system", "content": prompts.TRIAGE_SYSTEM},
        {"role": "user", "content": f"City: {city_data.city['name']}. Decide actions for the top {top_n} hotspots. "
                                    f"Their hotspot_id values are: {', '.join(top_ids)}."},
    ]
    steps = []
    parsed = None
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
            steps.append({"final_answer": msg.content})
            parsed = _parse_json(msg.content)
            break
        if parsed is None:
            # Out of steps or wrong format: ask once more in a fresh, tool-free request.
            steps.append({"note": "The AI did not give a usable final answer; asking it once more."})
            parsed = _direct_answer(city_data, ranked, top_n, steps)
    except AIUnavailable as e:
        steps.append({"note": f"AI lookups failed ({str(e)[:100]})."})
        try:
            parsed = _direct_answer(city_data, ranked, top_n, steps)
        except AIUnavailable as e2:
            steps.append({"note": f"AI unavailable ({str(e2)[:100]}): rule-based actions used."})
    if parsed is None:
        steps.append({"note": "No valid AI answer: rule-based actions used."})
        return {"decisions": rule_based_decisions(ranked, top_n), "steps": steps, "source": "rule-based"}
    decisions = validate_decisions(parsed, ranked, top_n)
    if any(d["source"] != "AI agent" for d in decisions):
        steps.append({"note": "Some AI decisions were invalid (unknown fire or action) and were replaced by the rules."})
    return _result(decisions, steps)
