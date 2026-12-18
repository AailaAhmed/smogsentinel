import streamlit as st

from config import settings
from config.cities import CITY_NAMES
from utils.cache import clear_ai_cache


def render_sidebar() -> dict:
    """City, mode, radius, days and refresh. Returns the choices as a dict."""
    with st.sidebar:
        st.header("🔥 SmogSentinel")
        st.caption("Where is the smoke coming from, and where should we look first?")
        city = st.selectbox("City", CITY_NAMES, key="city")
        mode = st.radio("Data mode", ["Demo", "Live"], horizontal=True, key="mode",
                        help="Demo uses a saved peak-smog week and works offline.")
        radius = st.select_slider("Search radius (km)", settings.RADIUS_OPTIONS_KM,
                                  value=settings.DEFAULT_RADIUS_KM, key="radius_km")
        days = st.slider("History (days)", 1, settings.MAX_FIRMS_DAYS, settings.DEFAULT_DAYS, key="days",
                         help="3 to 5 days are needed to judge whether a fire persists.")
        if st.button("🔄 Refresh data", width="stretch"):
            st.cache_data.clear()
            clear_ai_cache()
            st.session_state.pop("triage_results", None)
            st.rerun()
    return {"city": city, "mode": mode, "radius_km": radius, "days": days}
