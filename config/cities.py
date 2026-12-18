"""Cities shown in SmogSentinel (name, lat, lon). Add or remove cities here."""

CITIES = [
    {"name": "Lahore", "lat": 31.5204, "lon": 74.3587},
    {"name": "Faisalabad", "lat": 31.4504, "lon": 73.1350},
    {"name": "Rawalpindi", "lat": 33.5651, "lon": 73.0169},
    {"name": "Islamabad", "lat": 33.6844, "lon": 73.0479},
    {"name": "Gujranwala", "lat": 32.1877, "lon": 74.1945},
    {"name": "Multan", "lat": 30.1575, "lon": 71.5249},
    {"name": "Sialkot", "lat": 32.4945, "lon": 74.5229},
    {"name": "Sheikhupura", "lat": 31.7167, "lon": 73.9850},
    {"name": "Kasur", "lat": 31.1187, "lon": 74.4467},
    {"name": "Sahiwal", "lat": 30.6682, "lon": 73.1114},
]

CITY_NAMES = [c["name"] for c in CITIES]


def get_city(name: str) -> dict:
    for c in CITIES:
        if c["name"] == name:
            return c
    raise KeyError(f"Unknown city: {name}")
