-- weather_impact.sql
-- KPI 5: Does rain change the empty-station rate?
-- Compares the average KPI 1 in rainy runs vs dry runs.
-- (Needs some days of data with both rain and no rain to be meaningful.)

SELECT
    CASE WHEN is_rainy = 1 THEN 'rain' ELSE 'dry' END        AS weather,
    COUNT(DISTINCT run_id)                                   AS runs,
    ROUND(100.0 * SUM(is_empty) / COUNT(*), 1)               AS avg_empty_station_pct,
    ROUND(100.0 * SUM(is_full)  / COUNT(*), 1)               AS avg_full_station_pct
FROM v_station_snapshot
GROUP BY weather;
