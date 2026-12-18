"""Small display helpers: units, time text, map links, colours."""

COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass(deg) -> str:
    if deg is None:
        return "?"
    return COMPASS[int(((float(deg) % 360) + 22.5) // 45) % 8]


def wind_text(direction_from_deg, speed_kmh) -> str:
    if direction_from_deg is None or speed_kmh is None:
        return "No wind data"
    return f"{speed_kmh:.0f} km/h from {compass(direction_from_deg)} ({direction_from_deg:.0f}°)"


def fmt_eta(hours) -> str:
    if hours is None or hours != hours:  # None or NaN
        return "Wind too weak for an estimate"
    if hours < 1:
        return f"~{hours * 60:.0f} min (rough)"
    return f"~{hours:.1f} h (rough)"


def fmt_km(km) -> str:
    return "?" if km is None else f"{km:.0f} km"


def fmt_num(value, digits=0) -> str:
    if value is None or value != value:
        return "n/a"
    return f"{value:.{digits}f}"


def maps_link(lat, lon) -> str:
    return f"https://www.google.com/maps?q={lat:.5f},{lon:.5f}"


def score_colour(score) -> list:
    """Green (low) -> yellow -> red (high), as [r, g, b]."""
    s = max(0.0, min(100.0, float(score or 0))) / 100
    if s < 0.5:
        return [int(255 * s * 2), 200, 0]
    return [255, int(200 * (1 - (s - 0.5) * 2)), 0]


def hex_to_rgb(hex_colour: str) -> list:
    h = hex_colour.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
