# 🔥 SmogSentinel

A dashboard for environmental departments in Punjab. It combines NASA FIRMS satellite fire
detections with Open-Meteo wind and air-quality data. It then:

- finds possible fires upwind of a city
- ranks them by how urgently they should be checked (0 to 100, with a breakdown)
- uses an AI agent (Groq) to write an investigation brief and an Urdu dispatch message

**Python calculates, AI explains.** Every score, distance and ETA comes from code. The AI picks
actions only from a fixed list, and code checks its answers. Health guidance is fixed text from
`config/hazard_levels.py`.

## Run it on your computer

```bash
git clone https://github.com/<your-team>/smogsentinel.git
cd smogsentinel
python -m venv venv
# Windows: venv\Scripts\activate      Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   # Mac/Linux: cp ...
# put your keys in .streamlit/secrets.toml (Demo mode works without keys)
streamlit run app.py
```

Run the tests with `python -m pytest -q`.

## Keys (both free)

| Key | Where to get it |
| --- | --- |
| `FIRMS_MAP_KEY` | https://firms.modaps.eosdis.nasa.gov/api/map_key/ (sent by email) |
| `GROQ_API_KEY` | https://console.groq.com/keys |

## Demo data

`data/demo/` ships with a made-up **SAMPLE** week so the app works offline from day one (the banner says
so). Before presenting, replace it with a **real** past smog week:

```bash
python scripts/make_demo_data.py --history 2026-11-14   # real fires, air and wind for 10-14 Nov 2026
python scripts/pregenerate_ai.py --city Lahore --top 5   # save AI outputs for demo mode
```

## Cities

31 built-in cities (Punjab's main district cities plus Islamabad) live in `config/cities.py`. Users can
add any other Pakistani city or town in the sidebar ("Add a city"); it is found with the free Open-Meteo
geocoding service.

## Folder map

| Folder | Job |
| --- | --- |
| `config/` | all constants, city list, AQI bands and fixed guidance |
| `data/` | FIRMS and Open-Meteo clients, live/demo loader, demo files |
| `core/` | geometry, hotspot grouping, score, ETA, triage rules, hazard, exposure, pipeline |
| `ai/` | Groq client, prompts, agent tools, auto-triage, case brief, Q&A |
| `cases/` | case status and downloadable report |
| `ui/` | Streamlit components |
| `utils/` | formatting, caching, secrets |
| `scripts/` | demo data and AI pre-generation |
| `tests/` | unit tests |

Import rule: `config` and `utils` import nothing from the project; `data` and `core` import only
`config` and `utils`; `ai`, `cases` and `ui` may import `core`, `data`, `config` and `utils`;
`ui` never imports `ai` (app.py passes AI functions in). Nothing imports `app.py`.

## Limits

Satellite points are possible fires, not confirmed fires. Short or small fires, or fires under
cloud, can be missed. Wind changes, so upwind results and ETAs are estimates. The score weights
are our own estimates. Open-Meteo air quality is model-based, not a ground sensor. The downwind
cone shows direction only; it is not a dispersion model. Decisions about enforcement or public
health need human verification.

Weather and air-quality data by [Open-Meteo.com](https://open-meteo.com/). Fire data from
[NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/).
