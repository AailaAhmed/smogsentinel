import streamlit as st

from config import settings


def render_breakdown(hotspot: dict) -> None:
    """Score breakdown bars for the selected hotspot."""
    st.markdown(f"#### Estimated priority: {int(hotspot['score'])} / 100")
    for factor, pts in hotspot["breakdown"].items():
        max_pts = settings.SCORE_WEIGHTS[factor]
        st.progress(pts / max_pts if max_pts else 0, text=f"{factor}: {pts} / {max_pts}")
    st.caption("The weights are our own estimates, not an official standard. Use the score to decide where to "
               "look first.")
