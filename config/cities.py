"""Built-in cities (name, lat, lon): Punjab's main district cities plus Islamabad.
Users can add more in the app's sidebar ("Add a city")."""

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
    {"name": "Bahawalpur", "lat": 29.3956, "lon": 71.6836},
    {"name": "Sargodha", "lat": 32.0836, "lon": 72.6711},
    {"name": "Okara", "lat": 30.8138, "lon": 73.4534},
    {"name": "Gujrat", "lat": 32.5731, "lon": 74.0789},
    {"name": "Jhang", "lat": 31.2681, "lon": 72.3181},
    {"name": "Rahim Yar Khan", "lat": 28.4202, "lon": 70.2952},
    {"name": "Dera Ghazi Khan", "lat": 30.0459, "lon": 70.6403},
    {"name": "Chiniot", "lat": 31.7200, "lon": 72.9789},
    {"name": "Hafizabad", "lat": 32.0709, "lon": 73.6880},
    {"name": "Mandi Bahauddin", "lat": 32.5861, "lon": 73.4917},
    {"name": "Narowal", "lat": 32.1020, "lon": 74.8730},
    {"name": "Pakpattan", "lat": 30.3436, "lon": 73.3866},
    {"name": "Vehari", "lat": 30.0445, "lon": 72.3556},
    {"name": "Khanewal", "lat": 30.3017, "lon": 71.9321},
    {"name": "Muzaffargarh", "lat": 30.0703, "lon": 71.1933},
    {"name": "Jhelum", "lat": 32.9405, "lon": 73.7276},
    {"name": "Attock", "lat": 33.7660, "lon": 72.3609},
    {"name": "Mianwali", "lat": 32.5839, "lon": 71.5370},
    {"name": "Bahawalnagar", "lat": 29.9987, "lon": 73.2536},
    {"name": "Toba Tek Singh", "lat": 30.9709, "lon": 72.4826},
    {"name": "Nankana Sahib", "lat": 31.4500, "lon": 73.7069},
]

CITY_NAMES = [c["name"] for c in CITIES]


def get_city(name: str, cities: list | None = None) -> dict:
    for c in cities or CITIES:
        if c["name"] == name:
            return c
    raise KeyError(f"Unknown city: {name}")
