"""US EPA AQI bands with fixed colours and fixed health guidance.

The AI may quote this text but must never write its own health advice.
Confirm the limits and wording against the official US EPA AQI guide before the event.
Guidance is general information, not medical advice.
"""

HAZARD_LEVELS = [
    {"min": 0, "max": 50, "level": "Good", "colour": "Green", "hex": "#00e400",
     "guidance": "Normal outdoor activity."},
    {"min": 51, "max": 100, "level": "Moderate", "colour": "Yellow", "hex": "#ffff00",
     "guidance": "Unusually sensitive people may limit long outdoor exertion."},
    {"min": 101, "max": 150, "level": "Unhealthy for sensitive groups", "colour": "Orange", "hex": "#ff7e00",
     "guidance": "Children, older adults and people with heart or lung disease limit long outdoor exertion."},
    {"min": 151, "max": 200, "level": "Unhealthy", "colour": "Red", "hex": "#ff0000",
     "guidance": "Everyone limits long outdoor exertion; sensitive groups stay indoors."},
    {"min": 201, "max": 300, "level": "Very unhealthy", "colour": "Purple", "hex": "#8f3f97",
     "guidance": "Avoid outdoor activity; schools consider indoor-only."},
    {"min": 301, "max": 10_000, "level": "Hazardous", "colour": "Maroon", "hex": "#7e0023",
     "guidance": "Stay indoors; officials consider a public alert."},
]

UNKNOWN_LEVEL = {"min": None, "max": None, "level": "No data", "colour": "Grey", "hex": "#9e9e9e",
                 "guidance": "Air-quality reading not available."}
