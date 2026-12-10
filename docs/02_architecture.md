# 2. Pipeline architecture & costs

## 1. Overview

```mermaid
flowchart LR
    A[Vélib' API<br>station_information] --> E
    B[Vélib' API<br>station_status] --> E
    C[Open-Meteo API<br>current weather] --> E
    S((GitHub Actions<br>every 30 min)) --> E
    E[Extract<br>pipeline.py] --> CL[Clean<br>remove bad rows,<br>fix types, dedupe]
    CL --> L[Load<br>SQLite data/velib.db]
    L --> I[Integrate<br>SQL view joins<br>all sources]
    I --> K[KPIs<br>report.py + SQL]
    K --> R[docs/latest_kpis.md<br>committed to GitHub]
```

## 2. Data sources

| Source | Endpoint | What it contains | Update frequency at source |
|---|---|---|---|
| Vélib' station information | `.../Velib_Metropole/station_information.json` | ~1,400 stations: id, name, latitude/longitude, capacity | rarely changes |
| Vélib' station status | `.../Velib_Metropole/station_status.json` | live bikes (mechanical / e-bike) and free docks per station | about every minute |
| Open-Meteo | `api.open-meteo.com/v1/forecast?current=...` | temperature, precipitation, wind, weather code for Paris | every 15 min |

Both APIs are **free, public and need no API key**. Vélib' publishes in the international **GBFS** standard (General Bikeshare Feed Specification), so the same pipeline could be pointed at other cities.

## 3. Ingestion frequency: why every 30 minutes?
- Station status changes all the time; 30 minutes is enough to see the daily pattern (rush hours) while keeping data size small (about 1,400 rows × 48 runs = ~67,000 rows per day).
- That's 3 API calls per run, about **144 calls per day**, far below any reasonable rate limit.
- Every call is **retried up to 3 times** if it fails.
- A **quality gate** stops the run without saving anything if fewer than 100 valid stations come back, so a broken API response never pollutes the history.

## 4. Steps
1. **Scheduler**: GitHub Actions starts the job (cron `*/30 * * * *`), or by hand with "Run workflow".
2. **Extract**: `src/pipeline.py` downloads the 3 JSON files.
3. **Clean**: invalid, unknown, uninstalled, negative and duplicate rows are removed (details in [implementation](04_implementation.md)).
4. **Load**: rows are **appended** to SQLite (`station_status`, `weather`, `run_log`); station master data is **upserted** (insert new, update changed).
5. **Integrate**: `sql/integrate.sql` creates the view `v_station_snapshot`, joining status + stations + weather + run time with SQL.
6. **KPIs**: `src/report.py` runs the KPI queries and writes `docs/latest_kpis.md`.
7. **Store**: the job commits the updated database and report back to the repository, so every run is visible in the commit history.

### Data model
```
run_log (run_id PK, run_utc, stations_raw, stations_clean, rows_dropped, status)
   │1
   ├──n station_status (run_id, station_id, bikes, ebikes, docks, ...)  ──n──1 stations (station_id PK, name, lat, lon, capacity)
   └──1 weather (run_id PK, temperature, precipitation, is_rainy)
```

## 5. Costs

| Component | Current solution | Cost |
|---|---|---|
| Scheduler + compute | GitHub Actions (about 30 s per run) | **€0**: free for public repositories (private repos: ~1,440 min/month fits the free plan's monthly minutes) |
| Storage | SQLite file in the repo (grows a few MB per day) | **€0** |
| APIs | Vélib' open data, Open-Meteo (non-commercial use) | **€0** |
| **Total** | | **€0 / month** |

### Scaling option (AWS)
If the project grew (more cities, years of history), the same design maps 1:1 onto AWS:
EventBridge (schedule) → Lambda (pipeline.py) → S3 (raw JSON + Parquet) → AWS Glue (catalog / ETL) → Athena (the same SQL KPIs) → QuickSight (dashboard).
At this data volume, Lambda and EventBridge stay in the free tier and S3/Athena cost cents per month. Estimate exact figures with the [AWS Pricing Calculator](https://calculator.aws/). A commercial Open-Meteo plan would be needed for commercial use.

## 6. How the architecture supports the business goals
- **Automatic and repeatable** → the operator gets a continuous service-level measurement without manual work.
- **History** (append-only) → trends ("are we improving?") and rain-vs-dry comparisons become possible.
- **SQL integration** → combining availability with weather answers the planning question "do we need more trucks on rainy days?"
- **Zero cost** → no budget needed to start; the AWS path exists when it needs to scale.
