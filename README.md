# ⛅ Traveler's Weather: Full-Stack Weather App

**Author:** Nirmal Kumar Marimuthu · PM Accelerator AI Engineer Intern assessment

**Completed:** Tech Assessment #1 (Frontend) + #2 (Backend), i.e. Full Stack

A web app for travelers: enter any location (city, zip/postal code, landmark or GPS coordinates) or use your current location to get live weather, a 5-day forecast, UV, wind, rain chance, air quality and a "what to pack" list. Save trips (location + date range) to a database with full CRUD, export them to JSON / CSV / XML / Markdown / PDF, and explore each place on a map with YouTube travel videos.

---

## Table of contents
1. [Features mapped to the assessment](#features-mapped-to-the-assessment)
2. [Architecture](#architecture)
3. [Project structure](#project-structure)
4. [Setup & run](#setup--run)
5. [Environment variables](#environment-variables)
6. [Running tests](#running-tests)
7. [API reference](#api-reference)
8. [Design decisions](#design-decisions)
9. [Known limitations](#known-limitations)
10. [About PM Accelerator](#about-pm-accelerator)

---

## Features mapped to the assessment

### Tech Assessment #1: Frontend (React + Vite + TypeScript, no Python/Java frameworks)

| Requirement | Where / how |
|---|---|
| Enter a location: zip/postal code, GPS coordinates, landmarks, town, city | One search box (`SearchBar.tsx`); the backend detects the input type. Example chips: `Tokyo`, `Paris, Texas`, `10001`, `SW1A 1AA`, `Eiffel Tower`, `47.6, -122.3` |
| Weather for the user's current location | "Use my current location" → browser Geolocation API → `/api/weather/overview?lat&lon` (reverse-geocoded to a place name) |
| Show weather clearly with useful details | `CurrentWeatherCard.tsx`: temp, feels-like, humidity, wind + gusts + direction, UV (with band), rain chance, **air quality (US AQI)**, sunrise/sunset, today's high/low |
| Icons / images | WMO weather code → day/night-aware emoji icons (`utils/weather.ts`) |
| **1.1 Five-day forecast** | `ForecastGrid.tsx`: responsive CSS grid (5 across on desktop, wraps on tablet, 2 columns on phone) |
| **1.2 Error handling** | `ErrorBanner` with specific messages for: location not found, invalid dates, upstream API failure, upstream timeout, rate limiting, backend unreachable, offline (`navigator.onLine` banner), geolocation denied. Loading spinners everywhere; previous results stay visible when a new request fails |
| Responsive (desktop, tablet, phone) | CSS Grid (`auto-fit`/`minmax`) + Flexbox + media queries at 1024px and 640px; the saved-trips table becomes labelled cards on phones; no horizontal scrolling (verified with Playwright on iPad and iPhone 13 viewports) |
| Think like a traveler | **Travel tips** (what to pack / health / plan your day): umbrella, layers for big temperature swings, sunscreen for high UV, AQI warnings, "feels hotter/colder" alerts, best sightseeing day, local sunset time. °C/°F toggle. "Did you mean…?" for ambiguous or misspelled places |
| Name + PM Accelerator info | Footer on every page + **About** page with the PM Accelerator description |

### Tech Assessment #2: Backend (FastAPI + SQLModel + SQLite)

| Requirement | Where / how |
|---|---|
| Any location input + fuzzy match | `services/geocoding.py`: coordinates parsed locally (+ reverse geocode for the name); postal codes via Nominatim; cities via Open-Meteo with Nominatim fallback for landmarks; ranking by string similarity + population; qualifiers like `Paris, Texas`; typo recovery (`Londn` → London); returns `best` + `alternatives` + `ambiguous`/`fuzzy` flags; clear 404 when not found |
| **CREATE** with location + date range | `POST /api/records`: validates dates (valid, start ≤ end, ≤ 31 days, ≥ 1940-01-01, ≤ 16 days ahead), validates location by geocoding, fetches daily max/min temp + precipitation + weather code for every day, stores record + daily rows |
| **READ** | `GET /api/records` (all, newest first, optional `?q=` filter, with summary stats) and `GET /api/records/{id}` (with daily rows + packing tips) |
| **UPDATE** with validation | `PATCH /api/records/{id}`: edit location, dates or note. Merged date range re-validated, location re-geocoded, weather **re-fetched** when location/dates change. Raw temperatures are **not editable** (`extra="forbid"` → 422) |
| **DELETE** | `DELETE /api/records/{id}`: removes record and its daily rows (ORM cascade + SQLite `ON DELETE CASCADE`) |
| **2.3 Export** | `GET /api/export?format=…` (all) and `GET /api/records/{id}/export?format=…` (one) in **JSON, CSV, XML, Markdown, PDF** (fpdf2) |
| **2.2 API integration** | YouTube Data API v3 travel videos (`/api/records/{id}/videos`, friendly message if no key / quota exceeded); map data (`/api/records/{id}/map`) rendered with Leaflet + OpenStreetMap, with Google Maps / OSM links; Open-Meteo **air quality** API as a bonus |
| Current weather / 5-day forecast / reverse geocode | `GET /api/weather/current`, `GET /api/weather/forecast`, `GET /api/weather/overview` (both + tips in one call), `GET /api/geocode/reverse` |
| Error handling | One JSON shape for every error: `{"error": {"code", "message", "details"}}`. 404 location/record not found · 422 validation/invalid dates · 502 upstream error · 503 upstream rate limited · 504 upstream timeout · 500 unexpected. Transient network failures are retried once |
| Clean structure + tests | routers / services / models / schemas / database; **71 pytest tests** with all external APIs mocked (respx) |

---

## Architecture

```mermaid
flowchart LR
    subgraph Browser["Browser: React + Vite + TS"]
        UI[Pages: Weather / Saved trips / About]
        GEO[Geolocation API]
        MAP[Leaflet map]
    end

    subgraph API["FastAPI backend :8000"]
        R1[routers/weather.py]
        R2[routers/records.py]
        R3[routers/export.py]
        R4[routers/integrations.py]
        S1[services/geocoding.py]
        S2[services/weather.py]
        S3[services/travel_tips.py]
        S4[services/youtube.py]
        S5[services/exporter.py]
        DB[(SQLite via SQLModel<br/>weather_records 1─* daily_weather)]
    end

    OM[Open-Meteo<br/>forecast · archive · geocoding · air quality]
    NOM[Nominatim / OpenStreetMap]
    YT[YouTube Data API v3]
    OSM[OSM tile servers]

    UI -- "/api/* (Vite proxy)" --> R1 & R2 & R3 & R4
    GEO --> UI
    R1 --> S1 & S2 & S3
    R2 --> S1 & S2 & S3 & DB
    R3 --> S5 --> DB
    R4 --> S4 & DB
    S1 --> OM & NOM
    S2 --> OM
    S4 --> YT
    MAP --> OSM
```

**Request flow for "create a trip":** `POST /api/records` → Pydantic validates dates → `geocoding.geocode()` resolves the location (404 if unknown) → `weather.get_daily_range()` splits the range between the historical archive (older than ~90 days) and the forecast API (recent past + up to 16 days ahead) → record + daily rows saved in one transaction → response includes summary stats and packing tips. External calls happen *before* any DB write, so a failed API call never leaves a half-saved record.

---

## Project structure

```
weather-app/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, routers, error handlers
│   │   ├── config.py          # Settings from env / .env (pydantic-settings)
│   │   ├── database.py        # SQLite engine, FK pragma, session dependency
│   │   ├── models.py          # WeatherRecord 1─* DailyWeather (SQLModel tables)
│   │   ├── schemas.py         # Request/response models + validation
│   │   ├── errors.py          # AppError hierarchy + consistent JSON errors
│   │   ├── routers/           # weather.py, records.py, export.py, integrations.py
│   │   └── services/          # geocoding, weather, weather_codes, dates, travel_tips,
│   │                          # youtube, exporter, http (shared client + retry)
│   ├── tests/                 # pytest (APIs mocked with respx)
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── api/               # client.ts (typed fetch + ApiError), types.ts
│   │   ├── components/        # SearchBar, CurrentWeatherCard, ForecastGrid, TravelTips,
│   │   │                      # MapView, VideoList, LocationDetail, Layout, Status
│   │   ├── pages/             # HomePage, TripsPage, AboutPage
│   │   ├── hooks/             # useOnlineStatus
│   │   └── utils/             # weather icons/format, validation, °C/°F context
│   ├── vite.config.ts         # dev proxy /api → :8000
│   └── package.json
├── start.sh                   # one command to run both servers
├── .env.example
└── README.md
```

---

## Setup & run

**Prerequisites:** Python 3.10+ and Node.js 18+ (tested with Python 3.13 and Node 22).

### Option A: one command (macOS / Linux / Git Bash on Windows)

```bash
./start.sh
```

On first run it creates `.env` from `.env.example`, a Python virtualenv, and installs npm packages. Then open **http://127.0.0.1:5173** (API docs at **http://127.0.0.1:8000/docs**). `Ctrl+C` stops both.

### Option B: manually, in two terminals

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

The SQLite database (`backend/weather.db`) is created automatically on first start.

---

## Environment variables

Copy `.env.example` to `.env` in the project root. **Never commit `.env`** (it's in `.gitignore`).

| Variable | Default | Purpose |
|---|---|---|
| `YOUTUBE_API_KEY` | *(empty)* | YouTube Data API v3 key. Optional: without it the videos panel shows a friendly "turned off" message. Get one at Google Cloud Console → APIs & Services → enable *YouTube Data API v3* → Credentials |
| `DATABASE_URL` | `sqlite:///backend/weather.db` | SQLAlchemy URL |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed browser origins (only needed if you don't use the Vite proxy) |
| `HTTP_TIMEOUT` | `10` | Seconds before an outbound API call times out |
| `VITE_API_BASE` *(frontend, optional)* | *(empty)* | Absolute backend URL if the frontend is deployed separately |

Open-Meteo, Nominatim and OpenStreetMap tiles need **no API key**. Nominatim requests send the generic User-Agent `weather-app-assessment`.

---

## Running tests

```bash
cd backend
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pytest -q
```

71 tests cover: input-type detection, date-range rules, Pydantic schemas, geocoding (best match, alternatives, ambiguity, qualifiers, typo fuzzing, landmark fallback, postal codes, coordinates, caching), current/forecast endpoints, upstream timeout (504) / error (502) / rate limit (503) / retry, full CRUD (including "no half-saved record on failure", re-fetch on update, temperatures not editable, cascade delete), all 5 export formats, YouTube with/without key and quota errors, and map data. **No test touches the network** (all HTTP is mocked with `respx`), and "today" is frozen so date rules are deterministic.

Frontend type-check, lint and production build:
```bash
cd frontend
npm run lint
npm run build
```

---

## API reference

Interactive docs: **http://127.0.0.1:8000/docs** (Swagger UI).

| Method | Path | Description |
|---|---|---|
| GET | `/api/geocode?q=` | Resolve any location text → best + alternatives |
| GET | `/api/geocode/reverse?lat=&lon=` | Place name for GPS coordinates |
| GET | `/api/weather/current?q=` or `?lat=&lon=` | Current conditions + air quality + tips |
| GET | `/api/weather/forecast?q=&days=5` | Daily forecast (1–16 days) |
| GET | `/api/weather/overview?q=` | Current + 5-day + tips in one call |
| POST | `/api/records` | Create `{location, start_date, end_date, note?}` |
| GET | `/api/records[?q=]` | List all saved records |
| GET | `/api/records/{id}` | One record with daily rows |
| PATCH | `/api/records/{id}` | Update location / dates / note |
| DELETE | `/api/records/{id}` | Delete record + daily rows |
| GET | `/api/export?format=json\|csv\|xml\|md\|pdf` | Export all records |
| GET | `/api/records/{id}/export?format=…` | Export one record |
| GET | `/api/records/{id}/videos` | YouTube travel videos |
| GET | `/api/records/{id}/map` | Map coordinates, zoom, OSM/Google links |
| GET | `/api/videos?location=` | Videos for any place (live search page) |
| GET | `/api/health` | Health check |

Example:
```bash
curl -X POST http://127.0.0.1:8000/api/records -H "Content-Type: application/json" -d '{"location":"Eiffel Tower","start_date":"2026-11-20","end_date":"2026-11-26","note":"Paris trip"}'
```

Error example:
```json
{"error": {"code": "INVALID_DATE_RANGE", "message": "Date range is 50 days; the maximum is 31 days.", "details": [...]}}
```

---

## Design decisions

- **Backend owns all third-party calls.** The frontend only talks to `/api/*`, so API keys stay server-side, errors are normalised in one place, and the frontend stays simple.
- **Parent/child tables** (`weather_records` 1─* `daily_weather`) rather than a JSON blob: daily rows can be queried, exported row-by-row and cascade-deleted.
- **Weather is derived data**: users edit *inputs* (location, dates, note), never temperatures; changing inputs re-fetches from the source.
- **Archive vs forecast split**: Open-Meteo's forecast API serves roughly the last 92 days with no reporting lag, so the historical archive is only used for older dates. A range that spans both is fetched in two parts and merged.
- **Graceful degradation**: air quality, reverse-geocoding names and YouTube are "nice to have"; if they fail, the core weather still works.
- **Explainable travel tips**: small rule functions over UV, rain probability, wind, temperature swing, AQI and feels-like, which are easy to test and to extend.
- **Responsive without a UI framework**: plain CSS grid/flex + 2 breakpoints keeps the bundle small and the techniques visible.

---

## Known limitations

- **Free public APIs have rate limits.** Open-Meteo's free tier has daily limits (the app returns a clear 503 "rate limited" message); Nominatim asks for ≤ 1 request/second (geocoding results are cached in memory for an hour to help).
- **Date limits** are those of Open-Meteo: 1940-01-01 to 16 days ahead; max 31 days per record. "Today" is the server's local date, which may differ by a day from the location's local date near midnight.
- **Units**: data is stored in °C / km/h / mm; the °F toggle converts on the client. Exports are in metric.
- **PDF export** uses fpdf2's built-in fonts (Latin-1), so non-Latin place names (e.g. Japanese script) show as `?` in the PDF only. All other formats are full UTF-8.
- **No authentication** (per the brief: no row-level security needed); anyone with access can see/edit all records.
- **SQLite** is ideal for a demo/single instance; switch `DATABASE_URL` to PostgreSQL for multi-instance deployments. Tables are created at startup (no migrations).
- Fuzzy matching is heuristic (prefix search + string similarity + population); unusual misspellings may still return "not found" with suggestions on how to refine.
- The YouTube search is keyword-based (`"<place> travel guide"`), so results are only as relevant as YouTube's ranking.

---

## About PM Accelerator

*Official description from [Product Manager Accelerator on LinkedIn](https://www.linkedin.com/school/pmaccelerator/about/) · Website: [pmaccelerator.io](https://www.pmaccelerator.io/)*

> The Product Manager Accelerator Program is designed to support PM professionals through every stage of their careers. From students looking for entry-level jobs to Directors looking to take on a leadership role, our program has helped over hundreds of students fulfill their career aspirations.
>
> Our Product Manager Accelerator community are ambitious and committed. Through our program they have learnt, honed and developed new PM and leadership skills, giving them a strong foundation for their future endeavors.
>
> Here are the examples of services we offer. Check out our website (link under my profile) to learn more about our services.
>
> 🚀 **PMA Pro**<br>
> End-to-end product manager job hunting program that helps you master FAANG-level Product Management skills, conduct unlimited mock interviews, and gain job referrals through our largest alumni network. 25% of our offers came from tier 1 companies and get paid as high as $800K/year.
>
> 🚀 **AI PM Bootcamp**<br>
> Gain hands-on AI Product Management skills by building a real-life AI product with a team of AI Engineers, data scientists, and designers. We will also help you launch your product with real user engagement using our 100,000+ PM community and social media channels.
>
> 🚀 **PMA Power Skills**<br>
> Designed for existing product managers to sharpen their product management skills, leadership skills, and executive presentation skills
>
> 🚀 **PMA Leader**<br>
> We help you accelerate your product management career, get promoted to Director and product executive levels, and win in the board room.
>
> 🚀 **1:1 Resume Review**<br>
> We help you rewrite your killer product manager resume to stand out from the crowd, with an interview guarantee. Get started by using our FREE killer PM resume template used by over 14,000 product managers. https://www.drnancyli.com/pmresume
>
> 🚀 We also published over 500+ free training and courses. Please go to my YouTube channel https://www.youtube.com/c/drnancyli and Instagram @drnancyli to start learning for free today.

The same description appears on the app's **About** page (`frontend/src/pages/AboutPage.tsx`).
