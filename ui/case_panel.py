"""Case tab: breakdown, brief, checklist, Urdu dispatch, status, Q&A, report.

UI never imports ai/ (dependency rule). app.py passes the AI functions in as
callables: make_brief(hotspot) -> dict, ask(question, history) -> str.
"""

import streamlit as st

from cases.report import build_report
from cases.store import get_case, save_brief, set_status
from config import settings
from ui.breakdown import render_breakdown
from utils.formatting import fmt_eta, maps_link


def render_case_panel(hotspot: dict | None, city_data, radius_km: float, make_brief, ask) -> None:
    if hotspot is None:
        st.info("Select a hotspot on the Dashboard tab to open its case.")
        return
    hid = hotspot["hotspot_id"]
    case = get_case(hid)

    st.subheader(f"Case: hotspot {hid}")
    st.markdown(f"[Open location in Google Maps]({maps_link(hotspot['lat'], hotspot['lon'])}) · "
                f"{hotspot['distance_km']:.0f} km from {city_data.city['name']} · "
                f"{'upwind' if hotspot['upwind'] else 'not upwind'} · rough ETA {fmt_eta(hotspot.get('eta_hours'))} · "
                f"rule action: **{hotspot['rule_action']}**")

    left, right = st.columns([1, 1.4])
    with left:
        render_breakdown(hotspot)
        status = st.selectbox("Case status", settings.STATUS_OPTIONS,
                              index=settings.STATUS_OPTIONS.index(case["status"]), key=f"status_{hid}")
        if status != case["status"]:
            set_status(hid, status)
            st.toast(f"Status set to {status}")

    with right:
        if st.button("📝 Generate case brief", type="primary", key=f"brief_{hid}"):
            with st.spinner("Writing the brief..."):
                save_brief(hid, make_brief(hotspot))
        brief = case.get("brief")
        if brief:
            st.caption(f"🤖 {settings.AI_LABEL} Source: {brief.get('source', '?')}")
            st.markdown("**Summary**")
            st.write(brief["summary"])
            st.markdown("**Investigation checklist**")
            for i, item in enumerate(brief["checklist"], 1):
                st.markdown(f"{i}. {item}")
            st.markdown("**Urdu dispatch message** (facts inserted by code)")
            body = brief["dispatch"].replace("\n", "<br>")
            st.markdown(f"<div dir='rtl' style='text-align:right;font-size:1.1rem;line-height:1.9;"
                        f"padding:10px;border:1px solid #ddd;border-radius:8px'>{body}</div>",
                        unsafe_allow_html=True)
            st.code(brief["dispatch"], language=None)

    st.divider()
    st.markdown("**Ask about this hotspot** (answers use only this hotspot's data)")
    history = st.session_state.setdefault("chat_history", {}).setdefault(hid, [])
    for m in history:
        with st.chat_message(m["role"]):
            st.write(m["content"])
    question = st.chat_input("e.g. Why is this hotspot ranked so high?", key=f"chat_{hid}")
    if question:
        answer = ask(question, history)
        history += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
        st.rerun()

    st.divider()
    report = build_report(case, hotspot, {
        "city": city_data.city, "wind": city_data.wind, "air": city_data.air,
        "source_label": city_data.source_label, "fetched_at": city_data.fetched_at, "radius_km": radius_km,
    })
    st.download_button("⬇️ Download case report (.md)", report, file_name=f"smogsentinel_case_{hid}.md",
                       mime="text/markdown")
