# 3. KPIs

All KPIs are calculated **per pipeline run** in SQL (`sql/kpis.sql`, `sql/weather_impact.sql`) on the integrated view `v_station_snapshot`, which only contains stations that are open for renting. They are refreshed automatically in [latest_kpis.md](latest_kpis.md) after every run.

| # | KPI | Formula | Good direction | SQL file |
|---|---|---|---|---|
| 1 | **Empty-station rate** | stations with 0 bikes ÷ active stations × 100 | ↓ lower | `kpis.sql` |
| 2 | **Full-station rate** | stations with 0 free docks ÷ active stations × 100 | ↓ lower | `kpis.sql` |
| 3 | **Fleet availability** | Σ bikes parked ÷ Σ station capacity × 100 | depends (see below) | `kpis.sql` |
| 4 | **E-bike share** | Σ e-bikes parked ÷ Σ bikes parked × 100 | info | `kpis.sql` |
| 5 | **Weather impact** | avg. KPI 1 & 2 in rainy runs vs dry runs | info | `weather_impact.sql` |
| + | **Problem stations** | % of snapshots in which a station was empty | ↓ | `top_problem_stations.sql` |

## Why these KPIs, with references

**KPI 1 & 2 – empty and full stations.** The main operational problem in station-based bike-share is that riders create demand in an asymmetric pattern, which leaves stations without bikes or without docks. Operators fight this with rebalancing (O'Mahony & Shmoys, 2015). ITDP's *Bikeshare Planning Guide* names the availability of bikes and of docks as the main user consideration for station-based systems. Measuring how often stations are empty or full therefore measures service quality directly.

**KPI 3 – fleet availability.** Shows how much of the system's capacity is filled with bikes. If it's very low, there are too few bikes in the system (or many are being ridden right now, at rush hour). If it's very high, docks run out. Following it over the day shows peak usage. ITDP lists system sizing (bikes per dock / per population) among its basic system metrics.

**KPI 4 – e-bike share.** E-bikes are more expensive and need charging; their share among available bikes shows whether riders prefer them (they disappear first) and helps the operator plan fleet mix.

**KPI 5 – weather impact.** Weather is a known factor in cycling demand. Joining the weather source with availability tells the operator whether rainy periods need different rebalancing effort.

## How they are measured in the pipeline
1. Each run stores one snapshot per station (`station_status`) and one weather row (`weather`) under the same `run_id`.
2. `integrate.sql` joins them and adds the flags `is_empty = (bikes_available = 0)` and `is_full = (docks_available = 0)`.
3. `kpis.sql` groups by `run_id` and calculates the percentages, giving a **time series** with one KPI value every 30 minutes.
4. `weather_impact.sql` groups by `is_rainy` and compares averages. It becomes meaningful after several days that include both rain and dry weather.

## Limitations (honest view)
- A snapshot every 30 minutes can miss short empty periods between runs.
- "Empty" stations also hide **lost demand**: we don't see riders who wanted a bike and left (O'Mahony & Shmoys call this censored demand).
- Weather is one point for all of Paris (city centre), not per station.

## References
- O'Mahony, E. & Shmoys, D. B. (2015). *Data Analysis and Optimization for (Citi)Bike Sharing.* Proceedings of the AAAI Conference on Artificial Intelligence, 29(1). https://doi.org/10.1609/aaai.v29i1.9245
- ITDP – Institute for Transportation and Development Policy (2018). *The Bikeshare Planning Guide.* https://bikeshare.itdp.org/ (sections 3.1.1 "Establish metrics to evaluate performance", 4.1 "Planning station-based systems")
- MobilityData. *General Bikeshare Feed Specification (GBFS).* https://github.com/MobilityData/gbfs
- Vélib' Métropole open data (GBFS feed): https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole/station_status.json
- Open-Meteo Weather API: https://open-meteo.com/en/docs
