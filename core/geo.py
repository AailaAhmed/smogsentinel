"""Geometry helpers. Pure maths, no Streamlit."""

import math

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Straight-line (great-circle) distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def bearing_deg(lat1, lon1, lat2, lon2) -> float:
    """Bearing from point 1 to point 2 in degrees (0 = north, 90 = east)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def angle_diff_deg(a, b) -> float:
    """Smallest angle between two directions (0 to 180). 350 and 10 give 20."""
    d = abs((a - b) % 360)
    return 360 - d if d > 180 else d


def destination_point(lat, lon, bearing, distance_km) -> tuple:
    """Point reached by travelling distance_km from (lat, lon) on a bearing."""
    d = distance_km / EARTH_RADIUS_KM
    b = math.radians(bearing)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1), math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def cone_polygon(lat, lon, direction_deg, half_angle_deg, radius_km, steps=24) -> list:
    """Polygon [[lon, lat], ...] for a cone that starts at (lat, lon) and opens
    towards direction_deg. Used for both the upwind and the downwind cone."""
    points = [[lon, lat]]
    start = direction_deg - half_angle_deg
    for i in range(steps + 1):
        b = start + (2 * half_angle_deg) * i / steps
        plat, plon = destination_point(lat, lon, b, radius_km)
        points.append([plon, plat])
    points.append([lon, lat])
    return points


def in_bbox(lat, lon, bbox) -> bool:
    west, south, east, north = bbox
    return south <= lat <= north and west <= lon <= east
