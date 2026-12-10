-- integrate.sql
-- DATA INTEGRATION: joins the 3 sources into one big table (a VIEW).
--   station_status (Vélib' API, live)  +  stations (Vélib' API, master data)
--   + weather (Open-Meteo API)  + run_log (time of the run)
-- A VIEW is a saved SELECT: it is recalculated every time we query it,
-- so it always contains the newest runs.

DROP VIEW IF EXISTS v_station_snapshot;

CREATE VIEW v_station_snapshot AS
SELECT
    r.run_id,
    r.run_utc,
    s.station_id,
    st.name,
    st.capacity,
    s.bikes_available,
    s.mechanical_bikes,
    s.ebikes,
    s.docks_available,
    CASE WHEN s.bikes_available = 0 THEN 1 ELSE 0 END AS is_empty,
    CASE WHEN s.docks_available = 0 THEN 1 ELSE 0 END AS is_full,
    w.temperature_c,
    w.precipitation_mm,
    w.is_rainy
FROM station_status s
JOIN run_log  r  ON r.run_id  = s.run_id
JOIN stations st ON st.station_id = s.station_id
LEFT JOIN weather w ON w.run_id = s.run_id
WHERE s.is_renting = 1;          -- only stations that are actually open
