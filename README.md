# SmogSentinel

A dashboard for environmental departments in Punjab. It combines NASA FIRMS satellite fire
detections with Open-Meteo wind and air-quality data. It then:

- finds possible fires upwind of a city
- ranks them by how urgently they should be checked (0 to 100, with a breakdown)
- uses an AI agent (Groq) to write an investigation brief and an Urdu dispatch message

**Python calculates, AI explains.** Every score, distance and ETA comes from code. The AI picks
actions only from a fixed list, and code checks its answers. Health guidance is fixed text from
`config/hazard_levels.py`.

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
