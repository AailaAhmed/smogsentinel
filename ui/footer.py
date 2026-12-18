import streamlit as st


def render_footer() -> None:
    """Data attribution and disclaimer. Must be visible on every page."""
    st.divider()
    st.caption(
        "Weather and air-quality data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). "
        "Fire data from [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/). "
        "Satellite points are possible fire detections, not confirmed fires. Scores, ETAs and exposure are "
        "estimates to help decide where to look first. Health guidance is general, not medical advice. "
        "Enforcement and public-health decisions need human verification."
    )
