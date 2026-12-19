import streamlit as st

from config import settings
from config.cities import CITIES
from core.geo import in_bbox
from data.geocode import find_place
from utils.cache import clear_ai_cache


def _all_cities() -> list:
    return CITIES + st.session_state.setdefault("custom_cities", [])


def _add_city_box() -> None:
    with st.expander("Add a city"):
        name = st.text_input("City or town in Pakistan", key="add_city_name", placeholder="e.g. Kamoke")
        if st.button("Add city", width="stretch"):
            try:
                place = find_place(name)
            except Exception:
                st.error("Couldn't search right now. Adding a city needs an internet connection.")
                return
            if place is None:
                st.warning(f"Couldn't find '{name}' in Pakistan. Check the spelling.")
                return
            if any(c["name"].lower() == place["name"].lower() for c in _all_cities()):
                st.info(f"{place['name']} is already in the list.")
                st.session_state["_pending_city"] = next(
                    c["name"] for c in _all_cities() if c["name"].lower() == place["name"].lower())
                st.rerun()
            st.session_state["custom_cities"].append(
                {"name": place["name"], "lat": place["lat"], "lon": place["lon"]})
            if not in_bbox(place["lat"], place["lon"], settings.FETCH_BBOX):
                st.session_state["_add_note"] = (f"{place['name']} is outside the area where we collect fire data, "
                                                 "so only its air and wind will show.")
            st.session_state["_pending_city"] = place["name"]
            st.cache_data.clear()
            st.rerun()
        if st.session_state.get("_add_note"):
            st.caption(st.session_state.pop("_add_note"))
        for c in list(st.session_state["custom_cities"]):
            left, right = st.columns([3, 1])
            left.write(c["name"])
            if right.button("Remove", key=f"rm_{c['name']}"):
                st.session_state["custom_cities"].remove(c)
                st.cache_data.clear()
                st.rerun()
        st.caption("Added cities last until you close the page. In Demo mode they have no saved readings; "
                   "use Live to see their data.")


def render_sidebar() -> dict:
    """City, mode, search distance, days, refresh and add-a-city. Returns the choices as a dict."""
    cities = _all_cities()
    names = [c["name"] for c in cities]
    if "_pending_city" in st.session_state:
        st.session_state["city"] = st.session_state.pop("_pending_city")
    if st.session_state.get("city") not in names:
        st.session_state["city"] = names[0]

    with st.sidebar:
        st.header("SmogSentinel")
        st.caption("Where is the smoke coming from, and where should we look first?")
        city = st.selectbox("City", names, key="city")
        _add_city_box()
        mode = st.radio("Data mode", ["Demo", "Live"], horizontal=True, key="mode",
                        help="Demo = a saved smog week (works offline). Live = today's real satellite and air data.")
        radius = st.select_slider("Search distance around the city (km)", settings.RADIUS_OPTIONS_KM,
                                  value=settings.DEFAULT_RADIUS_KM, key="radius_km")
        days = st.slider("Days of fire history", 1, settings.MAX_FIRMS_DAYS, settings.DEFAULT_DAYS, key="days",
                         help="3 to 5 days are needed to judge whether a fire persists.")
        if st.button("Refresh data", width="stretch"):
            st.cache_data.clear()
            clear_ai_cache()
            st.session_state.pop("triage_results", None)
            st.session_state.pop("bulletin", None)
            st.rerun()
    return {"city": city, "mode": mode, "radius_km": radius, "days": days, "cities": _all_cities()}
