import pandas as pd
import pydeck as pdk
import streamlit as st

from config import settings
from config.cities import CITIES
from core.exposure import downwind_cities, downwind_direction
from core.geo import cone_polygon, destination_point
from utils.formatting import hex_to_rgb, place_label, score_colour


def render_map(city_data, ranked, selected: dict | None, city_ranking, radius_km: float,
               cities: list | None = None) -> None:
    """Hotspots (colour = score, size = FRP), city marker, wind line, upwind cone,
    and a downwind cone for the selected hotspot."""
    city, wind = city_data.city, city_data.wind or {}
    cities = cities or CITIES
    layers = []
    wind_from = wind.get("direction_from_deg")

    if wind_from is not None:
        cone = cone_polygon(city["lat"], city["lon"], wind_from, settings.UPWIND_HALF_ANGLE_DEG, radius_km)
        layers.append(pdk.Layer("PolygonLayer", data=[{"polygon": cone, "name": "Upwind cone"}],
                                get_polygon="polygon", get_fill_color=[30, 136, 229, 40],
                                get_line_color=[30, 136, 229, 160], line_width_min_pixels=1, pickable=False))
        end_lat, end_lon = destination_point(city["lat"], city["lon"], wind_from, radius_km * 0.6)
        layers.append(pdk.Layer("LineLayer", data=[{"from": [end_lon, end_lat], "to": [city["lon"], city["lat"]]}],
                                get_source_position="from", get_target_position="to",
                                get_color=[30, 136, 229], get_width=4))

    highlighted = []
    if selected is not None and wind_from is not None:
        down = cone_polygon(selected["lat"], selected["lon"], downwind_direction(wind_from),
                            settings.DOWNWIND_HALF_ANGLE_DEG, radius_km)
        layers.append(pdk.Layer("PolygonLayer", data=[{"polygon": down, "name": "Downwind cone"}],
                                get_polygon="polygon", get_fill_color=[229, 57, 53, 35],
                                get_line_color=[229, 57, 53, 160], line_width_min_pixels=1))
        highlighted = downwind_cities(selected, wind, cities, radius_km)

    if ranked is not None and not ranked.empty:
        pts = ranked[["hotspot_id", "lat", "lon", "score", "max_frp", "upwind", "distance_km", "bearing_deg"]].copy()
        pts["color"] = pts["score"].apply(score_colour)
        pts["radius"] = 800 + pts["max_frp"].clip(upper=100) * 80
        pts["label"] = pts.apply(lambda r: f"Possible fire {place_label(r.distance_km, r.bearing_deg, city['name'])}"
                                 f" · priority {int(r.score)}"
                                 + (" · smoke can reach the city" if r.upwind else ""), axis=1)
        layers.append(pdk.Layer("ScatterplotLayer", data=pts, get_position=["lon", "lat"],
                                get_fill_color="color", get_radius="radius", radius_min_pixels=3,
                                stroked=True, get_line_color=[40, 40, 40], line_width_min_pixels=1,
                                pickable=True))
        if selected is not None:
            layers.append(pdk.Layer("ScatterplotLayer", data=[selected], get_position=["lon", "lat"],
                                    get_fill_color=[0, 0, 0, 0], get_line_color=[0, 0, 0], stroked=True,
                                    filled=False, get_radius=6000, line_width_min_pixels=3))

    hex_by_city = dict(zip(city_ranking["City"], city_ranking["hex"])) if city_ranking is not None else {}
    cities = pd.DataFrame([{
        "name": c["name"], "lat": c["lat"], "lon": c["lon"],
        "color": hex_to_rgb(hex_by_city.get(c["name"], "#9e9e9e")) + [230 if c["name"] in highlighted else 120],
        "radius_m": 7000 if c["name"] == city["name"] else (6000 if c["name"] in highlighted else 4000),
        "label": c["name"] + (" (downwind of selected hotspot)" if c["name"] in highlighted else ""),
    } for c in cities])
    layers.append(pdk.Layer("ScatterplotLayer", data=cities, get_position=["lon", "lat"], get_fill_color="color",
                            get_radius="radius_m", radius_min_pixels=5, radius_max_pixels=12,
                            get_line_color=[0, 0, 0], stroked=True, line_width_min_pixels=2, pickable=True))
    layers.append(pdk.Layer("TextLayer", data=cities, get_position=["lon", "lat"], get_text="name",
                            get_size=13, get_color=[20, 20, 20], get_pixel_offset=[0, -18]))

    view = pdk.ViewState(latitude=city["lat"], longitude=city["lon"], zoom=6.3)
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_provider="carto",
                             map_style=pdk.map_styles.CARTO_LIGHT, tooltip={"text": "{label}"}),
                    width="stretch")
    st.caption("**How to read the map:** dots are possible fires (red = check first, green = lower priority; "
               "bigger = stronger fire). **Blue area** = the direction the wind is coming from, so fires inside it "
               "can send smoke to the city. **Red area** = where smoke from the selected fire may drift "
               "(direction only). Tap a dot for details.")
    if highlighted:
        st.caption("Cities that smoke from the selected fire may reach: " + ", ".join(highlighted))
