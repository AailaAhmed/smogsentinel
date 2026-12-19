import pandas as pd
import streamlit as st

from cases.store import status_of
from utils.formatting import eta_short, fire_strength, place_label


def render_priority_table(ranked, city_name: str = "the city") -> str | None:
    """Ranked list in plain language. Returns the selected hotspot_id."""
    st.subheader("Which fire should we check first?")
    if ranked is None or ranked.empty:
        st.info("No possible fires detected within the search distance. Try a larger distance or more days.")
        return None

    places = {r.hotspot_id: place_label(r.distance_km, r.bearing_deg, city_name) for r in ranked.itertuples()}
    table = pd.DataFrame({
        "Possible fire": ranked["hotspot_id"].map(places),
        "Priority": ranked["score"].astype(int),
        "Can smoke reach the city?": ranked["upwind"].map({True: "Yes (upwind)", False: "No"}),
        "Smoke may arrive in": ranked["eta_hours"].apply(eta_short),
        "Fire strength": ranked["max_frp"].apply(fire_strength),
        "Days burning": ranked["days_seen"].astype(int),
        "Suggested action": ranked["rule_action"],
        "Case status": ranked["hotspot_id"].map(status_of),
    })
    st.dataframe(
        table, hide_index=True, width="stretch", height=360,
        column_config={"Priority": st.column_config.ProgressColumn(
            "Priority", min_value=0, max_value=100, format="%d",
            help="0–100: our estimate of which fire to check first.")},
    )
    st.caption("Highest priority first. Fires that can't reach the city stay listed for reference.")

    ids = ranked["hotspot_id"].tolist()
    current = st.session_state.get("selected_hotspot_id")
    index = ids.index(current) if current in ids else 0
    selected = st.selectbox(
        "Pick a fire to open its case (and see where its smoke may drift on the map)", ids, index=index,
        format_func=lambda i: f"{places[i]} · priority {int(ranked.loc[ranked.hotspot_id == i, 'score'].iloc[0])}",
    )
    st.session_state["selected_hotspot_id"] = selected
    return selected
