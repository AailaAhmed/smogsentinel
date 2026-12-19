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
    with st.expander("Show how the AI worked (each data lookup it made)"):
        for i, step in enumerate(results.get("steps", []), 1):
            st.markdown(f"**Step {i}**")
            st.code(json.dumps(step, indent=2, ensure_ascii=False, default=str), language="json")
