# Vélib' Availability Pipeline – "Is there a bike for me?"

A small, automated data pipeline that measures **how often Paris Vélib' bike-share stations are empty or full**, and whether **weather** changes this. It runs by itself **every 30 minutes** and the history grows with every run.

| | |
|---|---|
| **Data sources** | Vélib' Métropole open data (GBFS API: station information + live station status) and Open-Meteo weather API |
| **Tools** | Python (standard library only), SQLite + SQL, GitHub Actions (scheduler) |
| **Frequency** | Every 30 minutes, about 48 runs per day |
| **Cost** | €0 (see [architecture](docs/02_architecture.md#5-costs)) |

## Documentation
1. [Business problem, stakeholders & value](docs/01_business.md)
2. [Pipeline architecture & costs](docs/02_architecture.md)
3. [KPIs & references](docs/03_kpis.md)
4. [Implementation, data cleaning & results](docs/04_implementation.md)
5. [Latest KPI report (auto-updated after every run)](docs/latest_kpis.md)

## Repository structure
```
.github/workflows/pipeline.yml   scheduler: runs the pipeline every 30 min
src/pipeline.py                  extract -> clean -> load -> integrate
src/report.py                    calculates KPIs, writes docs/latest_kpis.md
sql/schema.sql                   creates the tables
sql/integrate.sql                joins the 3 sources (SQL view)
sql/kpis.sql                     KPI 1-4 per run
sql/weather_impact.sql           KPI 5: rain vs dry
sql/top_problem_stations.sql     stations that are empty most often
data/velib.db                    the database (created by the first run)
```

## Run it yourself
```bash
python src/pipeline.py   # one pipeline run
python src/report.py     # recalculate the KPIs
```
Or on GitHub: **Actions → Velib data pipeline → Run workflow**.

## Synthetic data
No synthetic or AI-generated data is used. All data comes from public APIs.
