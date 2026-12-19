"""Run the AI once for the demo hotspots and save the outputs to
data/demo/demo_ai_outputs.json, so Demo mode shows real AI output with no internet.

Run from the project root (needs GROQ_API_KEY in .streamlit/secrets.toml):

    python scripts/pregenerate_ai.py --city Lahore --top 5
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ai.agent import auto_triage  # noqa: E402
from ai.case_brief import generate_case_brief  # noqa: E402
from ai.client import has_key  # noqa: E402
from config import settings  # noqa: E402
from core.pipeline import get_hotspots, rank_cities, rank_hotspots  # noqa: E402
from data.loader import DEMO_DIR, demo_ai_outputs, load_city_data  # noqa: E402


def main(cities: list, top: int) -> None:
    if not has_key():
        sys.exit("GROQ_API_KEY not found. Put it in .streamlit/secrets.toml first.")
    out = demo_ai_outputs()
    for name in cities:
        cd = load_city_data(name, "Demo", settings.MAX_FIRMS_DAYS)
        hotspots = get_hotspots(cd.fires)
        ranked = rank_hotspots(cd, settings.DEFAULT_RADIUS_KM, hotspots)
        city_rank = rank_cities(cd.extra["all_conditions"], hotspots, settings.DEFAULT_RADIUS_KM)
        cd.is_demo = False  # force a real AI call instead of reading saved output

        result = auto_triage(cd, ranked, settings.AGENT_TOP_N, city_rank)
        print(f"{name}: triage source = {result['source']}")
        out["triage"][name] = {"decisions": result["decisions"], "steps": result["steps"]}

        for h in ranked.head(top).to_dict("records"):
            brief = generate_case_brief(h, cd)
            print(f"  brief {h['hotspot_id']}: {brief['source']}")
            if brief["source"].startswith("AI"):
                out["briefs"][h["hotspot_id"]] = {k: brief[k] for k in ("summary", "checklist", "urdu_message")}

    cd = load_city_data(cities[0], "Demo", settings.MAX_FIRMS_DAYS)
    hotspots = get_hotspots(cd.fires)
    city_rank = rank_cities(cd.extra["all_conditions"], hotspots, settings.DEFAULT_RADIUS_KM)
    from ai import prompts  # noqa: E402
    from ai.client import ask  # noqa: E402
    msg = ask([{"role": "system", "content": prompts.BULLETIN_SYSTEM},
               {"role": "user", "content": json.dumps({"cities": city_rank.drop(columns=["hex"]).to_dict("records")},
                                                      default=str)}], json_mode=True)
    try:
        parsed = json.loads(msg.content or "{}")
        if parsed.get("english_summary") and parsed.get("urdu_summary"):
            out["bulletin"] = {"english_summary": parsed["english_summary"], "urdu_summary": parsed["urdu_summary"]}
            print("bulletin saved")
    except json.JSONDecodeError:
        print("bulletin: AI answer was not valid JSON, skipped")

    with open(DEMO_DIR / "demo_ai_outputs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False, default=str)
    print("Saved", DEMO_DIR / "demo_ai_outputs.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--city", nargs="+", default=["Lahore"])
    p.add_argument("--top", type=int, default=5)
    a = p.parse_args()
    main(a.city, a.top)
