import streamlit as st

from config import settings
from core.hazard import aqi_level
from utils.formatting import direction_word, eta_short, fmt_num, place_label


def _badge(text: str, bg: str, fg: str = "#000") -> str:
    return (f"<span style='background:{bg};color:{fg};padding:3px 10px;border-radius:12px;"
            f"font-weight:600;font-size:0.85rem'>{text}</span>")


def _summary(city_data, ranked, level) -> str:
    """One plain-language paragraph: what is happening and what to look at first."""
    name = city_data.city["name"]
    air, wind = city_data.air or {}, city_data.wind or {}
    parts = [f"**Air quality in {name} is {level['level']}** (AQI {fmt_num(air.get('us_aqi'))})."]
    if wind.get("direction_from_deg") is not None and wind.get("speed_kmh") is not None:
        parts.append(f"The wind is blowing from the {direction_word(wind['direction_from_deg'])} "
                     f"at {wind['speed_kmh']:.0f} km/h.")
    up = ranked[ranked["upwind"]] if ranked is not None and not ranked.empty else None
    if up is None or up.empty:
        parts.append("Satellites see **no possible fires upwind** right now, so today's smog is more likely "
                     "from other sources such as traffic, industry and still weather (small fires can be missed).")
    else:
        top = up.iloc[0]
        n = len(up)
        parts.append(f"**{n} possible fire{'s' if n > 1 else ''}** {'are' if n > 1 else 'is'} in the direction "
                     f"the wind is coming from, so {'their' if n > 1 else 'its'} smoke could reach the city.")
        where = place_label(top["distance_km"], top["bearing_deg"], name)
        eta = eta_short(top.get("eta_hours"))
        tail = f" Its smoke could arrive in {eta}." if eta != "—" else ""
        parts.append(f"Highest priority: the fire **{where}**.{tail}")
        timed = up.dropna(subset=["eta_hours"])
        if not timed.empty:
            soon = timed.loc[timed["eta_hours"].idxmin()]
            if soon["hotspot_id"] != top["hotspot_id"]:
                parts.append(f"Soonest smoke: from the fire **{place_label(soon['distance_km'], soon['bearing_deg'], name)}**,"
                             f" in {eta_short(soon['eta_hours'])}.")
    return " ".join(parts)


def render_air_card(city_data, ranked) -> None:
    """Top of the page: plain summary, readings with explanations, hazard badge, glossary."""
    if city_data.warning:
        st.warning(city_data.warning)
    if city_data.is_demo:
        st.info(f"{settings.DEMO_BANNER}: {city_data.fetched_at}")

    air, wind = city_data.air or {}, city_data.wind or {}
    level = aqi_level(air.get("us_aqi"))
    upwind = int(ranked["upwind"].sum()) if ranked is not None and not ranked.empty else 0

    st.markdown(_summary(city_data, ranked, level))

    c = st.columns(4)
    c[0].metric("Air quality index (AQI)", fmt_num(air.get("us_aqi")),
                help="0–500 scale. 0–50 is good; above 150 is unhealthy for everyone; above 300 is hazardous.")
    c[1].metric("Fine smoke particles (PM2.5)", f"{fmt_num(air.get('pm2_5'))} µg/m³",
                help="Tiny particles from smoke and exhaust that reach deep into the lungs. "
                     "The WHO daily guideline is 15 µg/m³.")
    direction = direction_word(wind.get("direction_from_deg")) if wind.get("direction_from_deg") is not None else "?"
    c[2].metric(f"Wind (from the {direction})", f"{fmt_num(wind.get('speed_kmh'))} km/h",
                help="The direction the wind is coming FROM. Smoke travels with the wind.")
    c[3].metric("Fires upwind", upwind,
                help="Possible fires in the direction the wind is coming from, within the search distance. "
                     "Their smoke can blow towards the city.")

    fg = "#fff" if level["level"] in ("Very unhealthy", "Hazardous", "Unhealthy") else "#000"
    source = _badge("LIVE DATA", "#1b5e20", "#fff") if not city_data.is_demo else _badge("DEMO DATA", "#ffb300")
    st.markdown(
        f"{_badge(level['level'], level['hex'], fg)} &nbsp; **What to do:** {level['guidance']} "
        f"<span style='opacity:0.6'>(general guidance, not medical advice)</span> &nbsp; {source}",
        unsafe_allow_html=True,
    )
    if wind.get("speed_kmh") is not None and wind["speed_kmh"] < settings.CALM_WIND_KMH:
        st.warning("The wind is almost still, so we can't tell reliably where smoke is coming from or when it "
                   "will arrive.")

    with st.expander("What do these words mean?"):
        st.markdown(
            "- **Possible fire (hotspot):** a spot where NASA satellites detected heat. Usually a burning field "
            "or waste fire, but it needs checking on the ground.\n"
            "- **Upwind:** in the direction the wind is coming from. Smoke from upwind fires can blow into the city.\n"
            "- **Priority (0–100):** our estimate of which fire to check first. It goes up when the fire is strong, "
            "close, burning for several days, upwind, and when the city air is already bad.\n"
            "- **Fire strength:** how much heat the satellite measured (in megawatts, MW). Low < 10, Medium 10–30, "
            "High > 30.\n"
            "- **Smoke may arrive in:** a rough time for smoke to travel to the city at today's wind speed.\n"
            "- **AQI levels:** Good → Moderate → Unhealthy for sensitive groups → Unhealthy → Very unhealthy → "
            "Hazardous."
        )
