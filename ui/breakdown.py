import streamlit as st

from config import settings

PLAIN_NAMES = {
    "Fire intensity (FRP)": "How strong the fire is",
    "Upwind alignment": "How directly the wind carries its smoke to the city",
    "City PM2.5": "How polluted the city air already is",
    "Proximity": "How close it is to the city",
    "Size and persistence": "How big it is and how many days it has burned",
}


def render_breakdown(hotspot: dict) -> None:
    """Why this fire got its priority, factor by factor."""
    st.markdown(f"#### Priority: {int(hotspot['score'])} out of 100")
    st.caption("Why? Each bar shows how many points this fire got for each reason.")
    for factor, pts in hotspot["breakdown"].items():
        max_pts = settings.SCORE_WEIGHTS[factor]
        st.progress(pts / max_pts if max_pts else 0, text=f"{PLAIN_NAMES.get(factor, factor)}: {pts} / {max_pts}")
    st.caption("The point values are our team's estimates, not an official standard.")
