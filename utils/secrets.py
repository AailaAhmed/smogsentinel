"""Read API keys from Streamlit secrets, then environment variables,
then .streamlit/secrets.toml (so scripts work outside Streamlit too)."""

import os
import tomllib
from pathlib import Path

_SECRETS_FILE = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"


def get_secret(name: str) -> str | None:
    try:
        import streamlit as st
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass
    if os.environ.get(name):
        return os.environ[name]
    if _SECRETS_FILE.exists():
        try:
            with open(_SECRETS_FILE, "rb") as f:
                value = tomllib.load(f).get(name)
            if value:
                return str(value)
        except Exception:
            pass
    return None
