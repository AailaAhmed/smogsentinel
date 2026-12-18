import pandas as pd
import streamlit as st

from cases.store import status_of
from utils.formatting import fmt_eta


def render_priority_table(ranked) -> str | None:
    """Ranked list with badges. Returns the selected hotspot_id."""
    st.subheader("Priority list")
    if ranked is None or ranked.empty:
        st.info("No detected hotspots within the search radius. Try a larger radius or more days.")
        return None

    table = pd.DataFrame({
        "Hotspot": ranked["hotspot_id"],
        "Score": ranked["score"].astype(int),
        "Upwind": ranked["upwind"].map({True: "🟦 Upwind", False: "Not upwind"}),
        "Distance (km)": ranked["distance_km"].round(0).astype(int),
        "Rough ETA": ranked["eta_hours"].apply(lambda h: fmt_eta(h) if h is not None and h == h else "-"),
        "Max FRP (MW)": ranked["max_frp"].round(1),
        "Days seen": ranked["days_seen"].astype(int),
        "Action (rules)": ranked["rule_action"],
        "Case status": ranked["hotspot_id"].map(status_of),
    })
    st.dataframe(
        table, hide_index=True, width="stretch", height=360,
        column_config={"Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d")},
    )

    ids = ranked["hotspot_id"].tolist()
    current = st.session_state.get("selected_hotspot_id")
    index = ids.index(current) if current in ids else 0
    selected = st.selectbox(
        "Select a hotspot to open its case", ids, index=index,
        format_func=lambda i: f"{i} · score {int(ranked.loc[ranked.hotspot_id == i, 'score'].iloc[0])}",
    )
    st.session_state["selected_hotspot_id"] = selected
    return selected
