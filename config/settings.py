"""All project constants in one place. Tune values here, never inside other files."""

APP_TITLE = "SmogSentinel"

# --- Areas (west, south, east, north) in degrees ---
# Wide box used to fetch fires: Pakistani Punjab plus the Indian side of the border,
# because smoke crosses the border in smog season.
FETCH_BBOX = (69.0, 27.5, 78.0, 34.5)
# Study area = Pakistani Punjab (rough box, approximate). Fires outside it get a
# "Regional air-quality advisory" instead of a local team.
STUDY_BBOX = (69.2, 27.7, 74.8, 34.1)

# --- Search ---
DEFAULT_RADIUS_KM = 200
RADIUS_OPTIONS_KM = [100, 150, 200, 250, 300]
DEFAULT_DAYS = 3
MAX_FIRMS_DAYS = 5  # FIRMS area API accepts 1 to 5 days per request
UPWIND_HALF_ANGLE_DEG = 45
DOWNWIND_HALF_ANGLE_DEG = 45  # kept separate so it can be narrowed
CALM_WIND_KMH = 3.0
GRID_DEG = 0.02  # hotspot grouping grid, about 2 km

# --- Priority score: max points per factor (must add up to 100) ---
SCORE_WEIGHTS = {
    "Fire intensity (FRP)": 30,
    "Upwind alignment": 25,
    "City PM2.5": 25,
    "Proximity": 10,
    "Size and persistence": 10,
}
FRP_CAP = 50.0  # MW; FRP at or above this gets full intensity points
PM25_LOW = 15.0
PM25_HIGH = 150.0
DETECTIONS_CAP = 10
DAYS_CAP = 3

# --- Triage ---
ACTION_REGIONAL = "Regional air-quality advisory"
ACTION_INSPECT = "Schedule ground inspection"
ACTION_URGENT = "Urgent verification"
ACTION_MONITOR = "Monitor"
ALLOWED_ACTIONS = [ACTION_URGENT, ACTION_INSPECT, ACTION_MONITOR, ACTION_REGIONAL]
URGENT_FRP_THRESHOLD = 20.0
OUTLOOK_ETA_LIMIT_H = 6.0
BULLETIN_MAX_CITIES = 10  # cities listed in the bulletin (plus any with a smoke warning)

# --- Cases ---
STATUS_OPTIONS = [
    "Waiting for verification",
    "Verified",
    "Dismissed",
    "Needs further investigation",
]

# --- AI (Groq) ---
GROQ_MODEL = "openai/gpt-oss-120b"  # confirm in Groq Console before the event
AI_TEMPERATURE = 0.2
AI_MAX_TOKENS = 2000
AGENT_MAX_ROUNDS = 6
AGENT_TOP_N = 3

# --- Data sources ---
FIRMS_SOURCE = "VIIRS_NOAA20_NRT"
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/{bbox}/{days}"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_HISTORY_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FIRMS_ARCHIVE_SOURCE = "VIIRS_NOAA21_NRT"  # used if near-real-time data for an older date is empty
LOCAL_TZ = "Asia/Karachi"
HTTP_TIMEOUT_S = 20

# --- Caching ---
FETCH_CACHE_TTL_S = 600  # about 10 minutes

DEMO_BANNER = "DEMO DATA"
AI_LABEL = "AI-generated, verify before acting."
