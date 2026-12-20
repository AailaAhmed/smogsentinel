"""Auto-triage tab. app.py passes in run_triage() -> dict so UI never imports ai/."""

import json

import streamlit as st

from config import settings
from utils.formatting import place_label


def render_triage(run_triage, ranked=None, city_name: str = "the city") -> None:
    st.subheader("AI suggestions: what to do about the top 3 fires")
    st.caption("The AI reads the fire data and picks one action for each of the 3 highest-priority fires, from a "
               "fixed list. Our code checks every answer; if the AI gets anything wrong, the app uses the "
               "department's fixed rules instead.")
    if st.button("Get AI suggestions", type="primary"):
        with st.spinner("Agent is inspecting the hotspots..."):
            st.session_state["triage_results"] = run_triage()

    results = st.session_state.get("triage_results")
    if not results:
        return
    st.caption(f"{settings.AI_LABEL} Source: {results['source']}")
    if not results["decisions"]:
        st.info("No hotspots to triage.")
    places = {}
    if ranked is not None and not ranked.empty:
        places = {r.hotspot_id: place_label(r.distance_km, r.bearing_deg, city_name) for r in ranked.itertuples()}
    for d in results["decisions"]:
        with st.container(border=True):
            st.markdown(f"**Fire {places.get(d['hotspot_id'], d['hotspot_id'])}** → **{d['action']}**")
            st.write(d["reason"])
            st.caption(f"Decided by: {d['source']} · ID {d['hotspot_id']}")
    with st.expander("Show how the AI worked (each step it took)"):
        steps = results.get("steps", [])
        if not steps:
            st.write("No steps recorded.")
        for i, step in enumerate(steps, 1):
            st.markdown(f"{i}. {_describe(step, places)}")
        if steps and st.toggle("Show technical details", key="triage_raw"):
            for i, step in enumerate(steps, 1):
                st.caption(f"Step {i}")
                st.code(json.dumps(step, indent=2, ensure_ascii=False, default=str), language="json")


def _describe(step: dict, places: dict) -> str:
    """One plain sentence per agent step."""
    def place(args):
        hid = str((args or {}).get("hotspot_id", ""))
        return places.get(hid, hid or "a fire")

    if "tool" in step:
        tool, args, result = step["tool"], step.get("args", {}), step.get("result", {})
        if tool == "get_city_conditions":
            return "Checked the city's current air quality and wind."
        if tool == "get_ranked_hotspots":
            n = len(result.get("hotspots", [])) if isinstance(result, dict) else args.get("top_n", "")
            return f"Looked up the {n} highest-priority fires."
        if tool == "get_hotspot_details":
            return f"Looked at the details of the fire {place(args)} (strength, days burning, distance)."
        if tool == "get_rule_suggestion":
            rule = result.get("rule_action") if isinstance(result, dict) else None
            return f"Checked what the department's rules suggest for the fire {place(args)}" + (
                f": **{rule}**." if rule else ".")
        if tool == "get_city_hazard_ranking":
            return "Checked which cities have the worst air right now."
        return f"Used the tool {tool}."
    if "final_answer" in step:
        return "Gave its final decision for each fire."
    if "note" in step:
        return f"_{step['note']}_"
    return "Other step."
