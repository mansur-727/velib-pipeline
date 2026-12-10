-- top_problem_stations.sql
-- Which stations are empty most often? -> where the operator should bring bikes first.

SELECT
    station_id,
    name,
    COUNT(*)                                   AS snapshots,
    ROUND(100.0 * SUM(is_empty) / COUNT(*), 1) AS empty_pct,
    ROUND(100.0 * SUM(is_full)  / COUNT(*), 1) AS full_pct
FROM v_station_snapshot
GROUP BY station_id, name
ORDER BY empty_pct DESC, snapshots DESC
LIMIT 10;
