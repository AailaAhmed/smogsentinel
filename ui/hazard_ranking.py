import streamlit as st

from config.hazard_levels import HAZARD_LEVELS


def _text_colour(hex_colour: str) -> str:
    return "#fff" if hex_colour.lower() in ("#ff0000", "#8f3f97", "#7e0023") else "#000"


def render_hazard_ranking(city_ranking, make_bulletin=None) -> None:
    """City hazard table with a colour band per city and the Outlook column."""
    st.subheader("Which cities are most at risk right now?")
    if city_ranking is None or city_ranking.empty:
        st.info("No city data available.")
        return
    shown = city_ranking.drop(columns=["hex"]).rename(columns={
        "AQI": "Air quality index", "Level": "Health level", "PM2.5": "Fine particles (PM2.5)",
        "Upwind hotspots": "Fires upwind", "Nearest smoke ETA (h)": "Nearest smoke arrives in (h)",
        "Outlook": "Warning"})
    shown = shown[["City", "Air quality index", "Health level", "Warning", "Fires upwind",
                   "Nearest smoke arrives in (h)", "Fine particles (PM2.5)"]]
    colours = dict(zip(city_ranking["City"], city_ranking["hex"]))

    def colour_row(row):
        hx = colours.get(row["City"], "#9e9e9e")
        style = f"background-color: {hx}; color: {_text_colour(hx)}; font-weight: 600"
        return [style if col == "Health level" else "" for col in row.index]

    styled = shown.style.apply(colour_row, axis=1).format(
        {"Air quality index": "{:.0f}", "Fine particles (PM2.5)": "{:.0f}", "Nearest smoke arrives in (h)": "{:.1f}"}, na_rep="-")
    st.dataframe(styled, hide_index=True, width="stretch", height=min(40 + 35 * len(shown), 1150),
                 column_config={"Warning": st.column_config.TextColumn("Warning", width="large")})
    st.caption("Worst air first. **Fires upwind** = possible fires whose smoke can blow towards that city. "
               "**Warning** appears when smoke could arrive within about 6 hours. Times are rough estimates.")
    with st.expander("What do the health levels mean?"):
        for b in HAZARD_LEVELS:
            hi = "+" if b["max"] > 500 else f"-{b['max']}"
            st.markdown(f"<span style='background:{b['hex']};color:{_text_colour(b['hex'])};padding:2px 8px;"
                        f"border-radius:8px'>{b['min']}{hi} {b['level']}</span> {b['guidance']}",
                        unsafe_allow_html=True)

    if make_bulletin is None:
        return
    st.divider()
    st.subheader("Daily bulletin for the department")
    st.caption("A short message to paste into WhatsApp or email. The AI writes the overview; every number and the "
               "health guidance are added by our code.")
    if st.button("Write today's bulletin", type="primary"):
        with st.spinner("Writing the bulletin..."):
            st.session_state["bulletin"] = make_bulletin()
    bulletin = st.session_state.get("bulletin")
    if bulletin:
        st.caption(f"AI-generated, check before sending. Source: {bulletin['source']}")
        en_tab, ur_tab = st.tabs(["English", "Urdu"])
        with en_tab:
            st.code(bulletin["english"], language=None, wrap_lines=True)
        with ur_tab:
            body = bulletin["urdu"].replace("\n", "<br>")
            st.markdown(f"<div dir='rtl' style='text-align:right;line-height:1.9'>{body}</div>",
                        unsafe_allow_html=True)
            st.code(bulletin["urdu"], language=None, wrap_lines=True)
        st.download_button("Download bulletin (.txt)", bulletin["english"] + "\n\n" + bulletin["urdu"],
                           file_name="smogsentinel_bulletin.txt", mime="text/plain")
