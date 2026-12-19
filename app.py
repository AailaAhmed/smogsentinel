"""SmogSentinel entry point: wiring only, no calculations."""

import streamlit as st

from ai.agent import auto_triage
from ai.bulletin import generate_city_bulletin
from ai.case_brief import generate_case_brief
from ai.qa import answer_question
from ai.tools import conditions_summary, hotspot_details
from config import settings
from core.pipeline import get_hotspots, hotspot_row, rank_cities, rank_hotspots
from data.loader import demo_ai_outputs, load_city_data
from ui.air_card import render_air_card
from ui.case_panel import render_case_panel
from ui.footer import render_footer
from ui.hazard_ranking import render_hazard_ranking
from ui.map_view import render_map
from ui.priority_table import render_priority_table
from ui.sidebar import render_sidebar
from ui.triage_view import render_triage
from utils.cache import ai_cache_get, ai_cache_key, ai_cache_set

st.set_page_config(page_title=settings.APP_TITLE, layout="wide")

opts = render_sidebar()
city_data = load_city_data(opts["city"], opts["mode"], opts["days"], opts["cities"])
hotspots = get_hotspots(city_data.fires)
ranked = rank_hotspots(city_data, opts["radius_km"], hotspots)
city_ranking = rank_cities(city_data.extra["all_conditions"], hotspots, opts["radius_km"], opts["cities"])
demo_ai = demo_ai_outputs() if city_data.is_demo else None
st.session_state["city_data"], st.session_state["ranked"] = city_data, ranked

st.title("SmogSentinel")
st.caption(f"{city_data.city['name']} · where is the smoke likely coming from, and where should we look first?")
render_air_card(city_data, ranked)

selected_id = st.session_state.get("selected_hotspot_id")
if ranked.empty or selected_id not in set(ranked["hotspot_id"]):
    selected_id = None if ranked.empty else ranked.iloc[0]["hotspot_id"]


def make_brief(hotspot):
    key = ai_cache_key("brief", hotspot["hotspot_id"], city_data.fetched_at)
    brief = ai_cache_get(key)
    if brief is None:
        brief = generate_case_brief(hotspot, city_data, demo_outputs=demo_ai)
        ai_cache_set(key, brief)
    return brief


def ask(question, history):
    hotspot = hotspot_row(ranked, st.session_state.get("selected_hotspot_id"))
    context = {"hotspot": hotspot_details(hotspot), "city_conditions": conditions_summary(city_data)}
    return answer_question(question, context, history)


def run_triage():
    result = auto_triage(city_data, ranked, settings.AGENT_TOP_N, city_ranking, demo_ai)
    result["city"] = city_data.city["name"]
    return result


def make_bulletin():
    key = ai_cache_key("bulletin", city_data.source_label, city_data.fetched_at)
    bulletin = ai_cache_get(key)
    if bulletin is None:
        bulletin = generate_city_bulletin(city_ranking, city_data.fetched_at, demo_ai)
        ai_cache_set(key, bulletin)
    return bulletin


if st.session_state.get("triage_results", {}).get("city") not in (None, city_data.city["name"]):
    st.session_state.pop("triage_results")

tab_dash, tab_triage, tab_case, tab_city = st.tabs(["Map & priorities", "AI suggestions", "Fire case", "City risk"])
with tab_dash:
    left, right = st.columns([1.2, 1])
    with right:
        selected_id = render_priority_table(ranked, city_data.city["name"]) or selected_id
    with left:
        render_map(city_data, ranked, hotspot_row(ranked, selected_id), city_ranking, opts["radius_km"],
                   opts["cities"])
with tab_triage:
    render_triage(run_triage, ranked, city_data.city["name"])
with tab_case:
    render_case_panel(hotspot_row(ranked, selected_id), city_data, opts["radius_km"], make_brief, ask)
with tab_city:
    render_hazard_ranking(city_ranking, make_bulletin)

render_footer()
