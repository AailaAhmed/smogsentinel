"""Cache helpers. AI outputs are cached per hotspot id and data time so the
same question is never sent to Groq twice in one session."""

import streamlit as st

_AI_KEY = "_ai_cache"


def ai_cache_key(kind: str, hotspot_id: str, data_time: str) -> str:
    return f"{kind}|{hotspot_id}|{data_time}"


def ai_cache_get(key: str):
    return st.session_state.setdefault(_AI_KEY, {}).get(key)


def ai_cache_set(key: str, value) -> None:
    st.session_state.setdefault(_AI_KEY, {})[key] = value


def clear_ai_cache() -> None:
    st.session_state[_AI_KEY] = {}
