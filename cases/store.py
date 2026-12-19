"""Cases live in st.session_state["cases"], keyed by hotspot_id.
Because hotspot_id is the rounded lat/lon, status survives a data refresh."""

from datetime import datetime, timezone

import streamlit as st

from config import settings


def _cases() -> dict:
    return st.session_state.setdefault("cases", {})


def get_case(hotspot_id: str) -> dict:
    cases = _cases()
    if hotspot_id not in cases:
        cases[hotspot_id] = {
            "hotspot_id": hotspot_id,
            "status": settings.STATUS_OPTIONS[0],
            "brief": None,
            "notes": "",
            "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
    return cases[hotspot_id]


def set_status(hotspot_id: str, status: str) -> None:
    if status not in settings.STATUS_OPTIONS:
        raise ValueError(f"Unknown status: {status}")
    case = get_case(hotspot_id)
    case["status"] = status
    case["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def save_brief(hotspot_id: str, brief: dict) -> None:
    get_case(hotspot_id)["brief"] = brief


def list_cases() -> list:
    return list(_cases().values())


def status_of(hotspot_id: str) -> str:
    case = _cases().get(hotspot_id)
    return case["status"] if case else "No case yet"
