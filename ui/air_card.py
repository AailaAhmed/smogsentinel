import streamlit as st

from config import settings
from core.hazard import aqi_level
from utils.formatting import fmt_num, wind_text


def _badge(text: str, bg: str, fg: str = "#000") -> str:
    return (f"<span style='background:{bg};color:{fg};padding:3px 10px;border-radius:12px;"
            f"font-weight:600;font-size:0.85rem'>{text}</span>")


def render_air_card(city_data, ranked) -> None:
    """Top row: PM2.5, PM10, AQI with hazard badge, wind, upwind count, Live/Demo badge."""
    if city_data.warning:
        st.warning(city_data.warning)
    if city_data.is_demo:
        st.info(f"🗂️ {settings.DEMO_BANNER}: {city_data.fetched_at}")

    air, wind = city_data.air or {}, city_data.wind or {}
    level = aqi_level(air.get("us_aqi"))
    upwind = int(ranked["upwind"].sum()) if ranked is not None and not ranked.empty else 0

    c = st.columns(5)
    c[0].metric("PM2.5 (µg/m³)", fmt_num(air.get("pm2_5")))
    c[1].metric("PM10 (µg/m³)", fmt_num(air.get("pm10")))
    c[2].metric("US AQI", fmt_num(air.get("us_aqi")))
    c[3].metric("Wind", wind_text(wind.get("direction_from_deg"), wind.get("speed_kmh")).split(" (")[0])
    c[4].metric("Upwind hotspots", upwind)

    fg = "#fff" if level["level"] in ("Very unhealthy", "Hazardous", "Unhealthy") else "#000"
    source = _badge("LIVE", "#1b5e20", "#fff") if not city_data.is_demo else _badge("DEMO", "#ffb300")
    st.markdown(
        f"{_badge(level['level'], level['hex'], fg)} &nbsp; {level['guidance']} "
        f"<span style='opacity:0.6'>(fixed guidance, not medical advice)</span> &nbsp; {source}",
        unsafe_allow_html=True,
    )
    if wind.get("speed_kmh") is not None and wind["speed_kmh"] < settings.CALM_WIND_KMH:
        st.warning("🌬️ Calm wind: the upwind result and smoke ETA are unreliable right now.")
