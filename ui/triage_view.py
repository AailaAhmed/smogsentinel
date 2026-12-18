"""Auto-triage tab. app.py passes in run_triage() -> dict so UI never imports ai/."""

import json

import streamlit as st

from config import settings


def render_triage(run_triage) -> None:
    st.subheader("Auto-triage: top hotspots")
    st.caption("The AI agent reads the ranked data with tools and picks one allowed action per hotspot. "
               "Code checks every answer; anything invalid falls back to the rule-based action.")
    if st.button("🤖 Run auto-triage", type="primary"):
        with st.spinner("Agent is inspecting the hotspots..."):
            st.session_state["triage_results"] = run_triage()

    results = st.session_state.get("triage_results")
    if not results:
        return
    st.caption(f"🤖 {settings.AI_LABEL} Source: {results['source']}")
    if not results["decisions"]:
        st.info("No hotspots to triage.")
    for d in results["decisions"]:
        with st.container(border=True):
            st.markdown(f"**Hotspot {d['hotspot_id']}** → `{d['action']}`")
            st.write(d["reason"])
            st.caption(f"Decided by: {d['source']}")
    with st.expander("Agent steps (tool calls)"):
        for i, step in enumerate(results.get("steps", []), 1):
            st.markdown(f"**Step {i}**")
            st.code(json.dumps(step, indent=2, ensure_ascii=False, default=str), language="json")
