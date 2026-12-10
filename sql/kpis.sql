-- kpis.sql
-- One row per pipeline run with all KPIs. report.py runs this query.

SELECT
    run_id,
    run_utc,
    COUNT(*)                                                    AS active_stations,

    -- KPI 1: Empty-station rate (% of open stations with 0 bikes)
    ROUND(100.0 * SUM(is_empty) / COUNT(*), 1)                  AS kpi1_empty_station_pct,

    -- KPI 2: Full-station rate (% of open stations with 0 free docks)
    ROUND(100.0 * SUM(is_full) / COUNT(*), 1)                   AS kpi2_full_station_pct,

    -- KPI 3: Fleet availability (bikes parked / total dock capacity)
    ROUND(100.0 * SUM(bikes_available) / NULLIF(SUM(capacity), 0), 1)
                                                                AS kpi3_fleet_availability_pct,

    -- KPI 4: E-bike share of the parked bikes
    ROUND(100.0 * SUM(ebikes) / NULLIF(SUM(bikes_available), 0), 1)
                                                                AS kpi4_ebike_share_pct,

    MAX(temperature_c)                                          AS temperature_c,
    MAX(precipitation_mm)                                       AS precipitation_mm,
    MAX(is_rainy)                                               AS is_rainy
FROM v_station_snapshot
GROUP BY run_id, run_utc
ORDER BY run_id;
