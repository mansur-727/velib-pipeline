# 1. Business problem, stakeholders & value

## The problem (use case)
Paris has a large public bike-share system, Vélib' Métropole. Users take a bike from one station and return it at another. Because people ride in uneven patterns (for example towards business districts in the morning and back home in the evening), stations become **unbalanced**:

- **Empty station**: a user arrives and there is **no bike**. That's a lost trip, a frustrated customer and maybe a car trip instead.
- **Full station**: a user wants to return a bike and there is **no free dock**. They have to ride to another station, which wastes time and generates complaints.

The operator fixes this with **rebalancing**: trucks move bikes from full stations to empty ones. Trucks and drivers are expensive, so the operator needs to know **where and when** stations are empty or full, and whether outside factors like **rain** change the pattern. Research done with New York's Citi Bike operator describes this rebalancing problem as the main management challenge of bike-share systems (O'Mahony & Shmoys, 2015).

**Business question:** *How often, where and under which weather conditions are Vélib' stations empty or full, and is the service level improving over time?*

## Stakeholders & value

| Stakeholder | What they need | Value from this pipeline |
|---|---|---|
| **Operator (Smovengo) – operations team** | Plan rebalancing truck routes | List of stations that are empty most often → send trucks where they matter, fewer wasted trips |
| **Operator – management** | Monitor service quality | Empty/full-station rate tracked every 30 min → a measurable service level |
| **City / Île-de-France Mobilités (contract owner)** | Check that the operator meets service quality | Independent, automated measurement from open data |
| **Users (riders)** | Find a bike or a dock | Better availability means fewer failed trips |
| **Urban planners** | Decide where to add stations or docks | Stations that are full very often are candidates for more capacity |

## Specific business benefits
1. **Lower operating cost**: rebalancing focused on the stations that need it most.
2. **Higher customer satisfaction**: fewer "no bike / no dock" situations.
3. **Better planning**: weather impact helps staff more or fewer trucks on rainy days.
4. **Transparency**: an automatically updated KPI report that anyone can read.
