# 4. Implementation

## 4.1 How to run
- **Automatically:** GitHub Actions runs `.github/workflows/pipeline.yml` every 30 minutes.
- **Manually:** GitHub → *Actions* → *Velib data pipeline* → *Run workflow*, or locally:
  ```bash
  python src/pipeline.py
  python src/report.py
  ```
No packages to install: only the Python standard library (`urllib`, `json`, `sqlite3`).

## 4.2 The code, step by step

### Extract (`src/pipeline.py` → `fetch_json`)
Downloads each endpoint with a 30-second timeout and **3 retries**. If an API is down after 3 tries, the run fails visibly (red ❌ in GitHub Actions) and nothing is saved.

### Clean (`clean_station_info`, `clean_station_status`, `clean_weather`)

| Rule | Why |
|---|---|
| Drop stations without id, latitude or longitude | can't be identified or located |
| Drop stations with capacity ≤ 0 | not a real, usable station |
| Drop status rows for stations not in station_information | can't be joined, would break the integration |
| Drop stations with `is_installed = 0` | not in service, would distort the KPIs |
| Drop rows with missing or negative bike/dock counts | physically impossible → data error |
| Remove duplicate station ids (dictionary keyed by id) | one row per station per run |
| Convert types (`int`, `float`), trim names | consistent types in the database |
| Unix timestamp → ISO UTC date | readable, comparable times |
| Split `num_bikes_available_types` into mechanical / e-bike | needed for KPI 4 |
| Derive `is_rainy` = precipitation > 0 | needed for KPI 5 |
| **Quality gate**: < 100 valid stations → stop, save nothing | protects the history from broken API responses |

The number of dropped rows is written to `run_log.rows_dropped` every run, so data quality is monitored over time too.

### Load (`load`)
- `run_log`: one new row per run → creates the `run_id`.
- `stations`: **upsert** (new stations are added, changed names/capacity are updated).
- `station_status` and `weather`: **append-only**, so the history keeps growing.

### Integrate (`sql/integrate.sql`)
A SQL **view** joins `station_status` + `stations` + `weather` + `run_log` on `run_id` / `station_id`. Only stations that are renting are included.

### KPIs (`src/report.py` + `sql/*.sql`)
Runs the KPI queries and writes the Markdown report [latest_kpis.md](latest_kpis.md).

### Schedule (`.github/workflows/pipeline.yml`)
`cron: "*/30 * * * *"` starts a fresh Ubuntu machine, runs both scripts, then **commits** the updated database and report back to the repo. `concurrency` makes sure two runs never overlap.

## 4.3 Proof that the pipeline runs repeatedly
- **Actions tab**: a list of successful scheduled runs with timestamps.
- **Commit history**: one commit "Pipeline run YYYY-MM-DD HH:MM UTC" per run.
- **`run_log` table / KPI report**: "Number of pipeline runs so far" increases with every run.

_Screenshots:_
![Pipeline runs](actions_runs.png%20%282%29.png)

## 4.4 Results & interpretation
See the always-current numbers in [latest_kpis.md](latest_kpis.md).

**First results (run 1, 10 December 2026, 11:34 UTC):**

- The pipeline found **1,502 active Vélib' stations**.
- **8.8 %** of active stations were **empty** (no bike available) and **4.4 %** were **full** (no free dock). Empty stations are about twice as common as full ones, so the bigger service problem is missing bikes.
- **Fleet availability was 41 %**: about 4 out of 10 docks had a bike. The rest were free or their bikes were being ridden.
- **E-bikes were 39.4 %** of the parked bikes.
- **Problem stations:** after only a few runs, each station has very few snapshots, so a station that was empty once shows "100 %". This ranking becomes reliable once the pipeline has collected many runs over several days.
- **Rain vs dry (KPI 5):** not enough data yet. The pipeline keeps collecting every 30 minutes, so this comparison will become meaningful over the coming days.

**Update after 7 runs (12:34–14:33 Paris time):** the empty-station rate fell from 8.8 % to 7.3 % over lunchtime. 10 stations were empty in all 7 snapshots. 7 of them are on Paris's hills (Ménilmontant, Buttes-Chaumont, Montmartre), likely because riders go downhill but rarely uphill.

**Interpretation for the operator:** even at midday, between 1 in 11 and 1 in 14 stations had no bike. Rebalancing should focus on bringing bikes to empty stations rather than emptying full ones. The automatically updated [KPI report](latest_kpis.md) shows the current values after every run.

<!-- Fill in after your runs, e.g.:
- Over N runs, on average X % of active stations were empty and Y % were full.
- Empty stations are a bigger problem than full stations (or the other way round).
- The empty rate was highest at HH:MM (rush hour), which matches the commuting pattern.
- Station "…" was empty in Z % of the snapshots → a priority for rebalancing.
- E-bikes make up only E % of parked bikes → they are taken first; riders prefer them.
- Rain vs dry: not enough data yet / the empty rate was lower when it rained (fewer riders).
-->

## 4.5 Future improvements
- Add a third source (e.g. public-transport disruptions or events) to explain demand peaks.
- Move to AWS (EventBridge → Lambda → S3 → Glue → Athena) for longer history.
- A dashboard (map of problem stations).
- Alert the operations team when the empty-station rate goes above a threshold.
