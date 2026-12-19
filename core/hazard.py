"""Map a US AQI value to its fixed hazard band, colour and guidance text."""

from config.hazard_levels import HAZARD_LEVELS, UNKNOWN_LEVEL


def aqi_level(aqi) -> dict:
    """Return {"level", "colour", "hex", "guidance"} for a US AQI value.
    Guidance always comes from config/hazard_levels.py, never from the AI."""
    if aqi is None or aqi != aqi:
        return dict(UNKNOWN_LEVEL)
    value = int(round(float(aqi)))
    for band in HAZARD_LEVELS:
        if band["min"] <= value <= band["max"]:
            return dict(band)
    return dict(HAZARD_LEVELS[-1] if value > 0 else HAZARD_LEVELS[0])
