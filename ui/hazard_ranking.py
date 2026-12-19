import streamlit as st

from config.hazard_levels import HAZARD_LEVELS


def _text_colour(hex_colour: str) -> str:
    return "#fff" if hex_colour.lower() in ("#ff0000", "#8f3f97", "#7e0023") else "#000"


def render_hazard_ranking(city_ranking) -> None:
    """City hazard table with a colour band per city and the Outlook column."""
    st.subheader("Which cities are most at risk right now?")
    if city_ranking is None or city_ranking.empty:
        st.info("No city data available.")
        return
    shown = city_ranking.drop(columns=["hex"])
    colours = dict(zip(city_ranking["City"], city_ranking["hex"]))

    def colour_row(row):
        hx = colours.get(row["City"], "#9e9e9e")
        style = f"background-color: {hx}; color: {_text_colour(hx)}; font-weight: 600"
        return [style if col == "Level" else "" for col in row.index]

    styled = shown.style.apply(colour_row, axis=1).format(
        {"AQI": "{:.0f}", "PM2.5": "{:.1f}", "Nearest smoke ETA (h)": "{:.1f}"}, na_rep="-")
    st.dataframe(styled, hide_index=True, width="stretch")
    st.caption("Sorted by current US AQI, highest first. Outlook appears when an upwind hotspot has a rough "
               "ETA within the limit and wind is at least 3 km/h. Estimated exposure shows direction only.")
    with st.expander("AQI levels and fixed guidance"):
        for b in HAZARD_LEVELS:
            hi = "+" if b["max"] > 500 else f"-{b['max']}"
            st.markdown(f"<span style='background:{b['hex']};color:{_text_colour(b['hex'])};padding:2px 8px;"
                        f"border-radius:8px'>{b['min']}{hi} {b['level']}</span> {b['guidance']}",
                        unsafe_allow_html=True)
