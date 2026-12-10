-- schema.sql
-- Creates the tables of our small data warehouse (SQLite).
-- "IF NOT EXISTS" means: running this every time is safe, it never deletes data.

-- 1) One row per pipeline run (our "logbook").
CREATE TABLE IF NOT EXISTS run_log (
    run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_utc         TEXT NOT NULL,      -- when the run happened (UTC)
    stations_raw    INTEGER,            -- rows received from the API
    stations_clean  INTEGER,            -- rows kept after cleaning
    rows_dropped    INTEGER,            -- rows removed by cleaning
    status          TEXT                -- 'ok' or 'error'
);

-- 2) Station master data (name, location, capacity). Changes rarely.
CREATE TABLE IF NOT EXISTS stations (
    station_id   TEXT PRIMARY KEY,
    name         TEXT,
    lat          REAL,
    lon          REAL,
    capacity     INTEGER,
    updated_utc  TEXT
);

-- 3) Snapshot of every station at every run (this table GROWS each run).
CREATE TABLE IF NOT EXISTS station_status (
    run_id              INTEGER NOT NULL,
    station_id          TEXT NOT NULL,
    bikes_available     INTEGER,
    mechanical_bikes    INTEGER,
    ebikes              INTEGER,
    docks_available     INTEGER,
    is_renting          INTEGER,
    is_returning        INTEGER,
    last_reported_utc   TEXT,
    PRIMARY KEY (run_id, station_id)
);

-- 4) Weather in Paris at every run (source 2).
CREATE TABLE IF NOT EXISTS weather (
    run_id           INTEGER PRIMARY KEY,
    observed_utc     TEXT,
    temperature_c    REAL,
    precipitation_mm REAL,
    wind_kmh         REAL,
    weather_code     INTEGER,
    is_rainy         INTEGER   -- 1 if precipitation > 0, else 0
);
