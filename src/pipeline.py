"""
pipeline.py  -  Vélib' availability + weather data pipeline
============================================================

What it does, in 4 steps (Extract -> Clean -> Load -> Integrate):

  1. EXTRACT   : call 3 API endpoints
                 - Vélib' station_information (names, location, capacity)
                 - Vélib' station_status      (bikes / docks right now)
                 - Open-Meteo current weather (Paris)
  2. CLEAN     : remove bad rows, fix types, remove duplicates
  3. LOAD      : append the snapshot to the SQLite database data/velib.db
  4. INTEGRATE : (re)create the SQL view that joins all sources

It is run automatically every 30 minutes by GitHub Actions
(.github/workflows/pipeline.yml). Every run ADDS new rows, it never
overwrites old ones, so the history grows over time.

Only the Python standard library is used -> nothing to install.
"""

import json
import sqlite3
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------- settings
ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "velib.db"
SQL_DIR = ROOT / "sql"

VELIB_BASE = "https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole"
URL_STATION_INFO = f"{VELIB_BASE}/station_information.json"
URL_STATION_STATUS = f"{VELIB_BASE}/station_status.json"
URL_WEATHER = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=48.8566&longitude=2.3522"
    "&current=temperature_2m,precipitation,wind_speed_10m,weather_code"
    "&timezone=UTC"
)


# ================================================================ 1. EXTRACT
def fetch_json(url, mock_dir=None, mock_name=None, retries=3):
    """Download a URL and return it as a Python dict.
    Tries up to 3 times, because APIs sometimes fail for a second.
    mock_dir is only used for testing without internet."""
    if mock_dir:
        return json.loads((Path(mock_dir) / mock_name).read_text())

    last_error = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "student-data-pipeline"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # network error, timeout, bad JSON...
            last_error = e
            print(f"  attempt {attempt} failed for {url}: {e}")
    raise RuntimeError(f"Could not download {url}: {last_error}")


def to_int(value):
    """Turn a value into an int. Returns None if impossible (e.g. missing)."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ================================================================ 2. CLEAN
def clean_station_info(raw):
    """Keep only valid stations: must have an id, coordinates and capacity > 0."""
    cleaned = {}
    for st in raw.get("data", {}).get("stations", []):
        sid = st.get("station_id")
        lat, lon = to_float(st.get("lat")), to_float(st.get("lon"))
        capacity = to_int(st.get("capacity"))
        if sid is None or lat is None or lon is None:
            continue                      # no id or no location -> useless
        if capacity is None or capacity <= 0:
            continue                      # a station without docks is not real
        cleaned[str(sid)] = {             # dict key = id -> removes duplicates
            "station_id": str(sid),
            "name": (st.get("name") or "").strip(),
            "lat": lat,
            "lon": lon,
            "capacity": capacity,
        }
    return list(cleaned.values())


def split_bike_types(types_list):
    """Vélib' gives bike types as a list like [{"mechanical": 3}, {"ebike": 2}].
    Return (mechanical, ebike)."""
    mech, ebike = 0, 0
    for item in types_list or []:
        if isinstance(item, dict):
            mech += to_int(item.get("mechanical")) or 0
            ebike += to_int(item.get("ebike")) or 0
    return mech, ebike


def clean_station_status(raw, known_station_ids):
    """Clean the live status. Rules (each one is explained in docs/04_implementation.md):
      - drop rows without station_id
      - drop stations we don't know (not in station_information)
      - drop stations that are not installed
      - drop rows with missing or negative bike/dock counts
      - remove duplicate station_ids (keep the last one)
      - convert the unix timestamp to a readable UTC date
    """
    cleaned = {}
    for st in raw.get("data", {}).get("stations", []):
        sid = st.get("station_id")
        if sid is None or str(sid) not in known_station_ids:
            continue
        if to_int(st.get("is_installed")) == 0:
            continue
        bikes = to_int(st.get("num_bikes_available", st.get("numBikesAvailable")))
        docks = to_int(st.get("num_docks_available", st.get("numDocksAvailable")))
        if bikes is None or docks is None or bikes < 0 or docks < 0:
            continue
        mech, ebike = split_bike_types(st.get("num_bikes_available_types"))
        last_rep = to_int(st.get("last_reported"))
        cleaned[str(sid)] = {
            "station_id": str(sid),
            "bikes_available": bikes,
            "mechanical_bikes": mech,
            "ebikes": ebike,
            "docks_available": docks,
            "is_renting": to_int(st.get("is_renting")) or 0,
            "is_returning": to_int(st.get("is_returning")) or 0,
            "last_reported_utc": (
                datetime.fromtimestamp(last_rep, tz=timezone.utc).isoformat()
                if last_rep else None
            ),
        }
    return list(cleaned.values())


def clean_weather(raw):
    cur = raw.get("current", {})
    precip = to_float(cur.get("precipitation"))
    return {
        "observed_utc": cur.get("time"),
        "temperature_c": to_float(cur.get("temperature_2m")),
        "precipitation_mm": precip,
        "wind_kmh": to_float(cur.get("wind_speed_10m")),
        "weather_code": to_int(cur.get("weather_code")),
        "is_rainy": 1 if (precip or 0) > 0 else 0,
    }


# ================================================================ 3. LOAD
def run_sql_file(conn, filename):
    conn.executescript((SQL_DIR / filename).read_text(encoding="utf-8"))


def load(conn, run_utc, stations, statuses, weather, raw_count):
    cur = conn.cursor()

    # logbook row -> gives us a new run_id
    cur.execute(
        "INSERT INTO run_log (run_utc, stations_raw, stations_clean, rows_dropped, status) "
        "VALUES (?, ?, ?, ?, 'ok')",
        (run_utc, raw_count, len(statuses), raw_count - len(statuses)),
    )
    run_id = cur.lastrowid

    # master data: insert new stations, update changed ones ("upsert")
    cur.executemany(
        """INSERT INTO stations (station_id, name, lat, lon, capacity, updated_utc)
           VALUES (:station_id, :name, :lat, :lon, :capacity, :updated_utc)
           ON CONFLICT(station_id) DO UPDATE SET
             name=excluded.name, lat=excluded.lat, lon=excluded.lon,
             capacity=excluded.capacity, updated_utc=excluded.updated_utc""",
        [{**s, "updated_utc": run_utc} for s in stations],
    )

    # snapshot: always appended
    cur.executemany(
        """INSERT INTO station_status (run_id, station_id, bikes_available, mechanical_bikes,
               ebikes, docks_available, is_renting, is_returning, last_reported_utc)
           VALUES (:run_id, :station_id, :bikes_available, :mechanical_bikes, :ebikes,
               :docks_available, :is_renting, :is_returning, :last_reported_utc)""",
        [{**s, "run_id": run_id} for s in statuses],
    )

    cur.execute(
        """INSERT INTO weather (run_id, observed_utc, temperature_c, precipitation_mm,
               wind_kmh, weather_code, is_rainy)
           VALUES (:run_id, :observed_utc, :temperature_c, :precipitation_mm,
               :wind_kmh, :weather_code, :is_rainy)""",
        {**weather, "run_id": run_id},
    )
    conn.commit()
    return run_id


# ================================================================ main
def main(mock_dir=None):
    run_utc = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    print(f"Pipeline run at {run_utc}")

    # 1. EXTRACT
    raw_info = fetch_json(URL_STATION_INFO, mock_dir, "station_information.json")
    raw_status = fetch_json(URL_STATION_STATUS, mock_dir, "station_status.json")
    raw_weather = fetch_json(URL_WEATHER, mock_dir, "weather.json")
    raw_count = len(raw_status.get("data", {}).get("stations", []))
    print(f"  extracted: {raw_count} station statuses")

    # 2. CLEAN
    stations = clean_station_info(raw_info)
    statuses = clean_station_status(raw_status, {s["station_id"] for s in stations})
    weather = clean_weather(raw_weather)
    print(f"  cleaned  : {len(stations)} stations, {len(statuses)} statuses "
          f"({raw_count - len(statuses)} rows dropped)")

    # Quality gate: if almost nothing is left, something is wrong -> stop.
    if len(statuses) < 100:
        raise RuntimeError("Too few valid stations - API problem? Nothing was saved.")

    # 3. LOAD  +  4. INTEGRATE
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    run_sql_file(conn, "schema.sql")
    run_id = load(conn, run_utc, stations, statuses, weather, raw_count)
    run_sql_file(conn, "integrate.sql")
    total_runs = conn.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    conn.close()
    print(f"  loaded   : run_id={run_id}, total runs in database = {total_runs}")


if __name__ == "__main__":
    mock = sys.argv[sys.argv.index("--mock") + 1] if "--mock" in sys.argv else None
    main(mock)
