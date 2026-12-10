"""
report.py  -  calculates the KPIs and writes them to docs/latest_kpis.md

Runs right after pipeline.py (in the same GitHub Actions job), so the
KPI report in the repository is refreshed automatically after every run.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "velib.db"
SQL_DIR = ROOT / "sql"
OUT = ROOT / "docs" / "latest_kpis.md"


def query(conn, sql_file):
    cur = conn.execute((SQL_DIR / sql_file).read_text(encoding="utf-8"))
    headers = [d[0] for d in cur.description]
    return headers, cur.fetchall()


def to_markdown_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "---|" * len(headers)]
    for r in rows:
        lines.append("| " + " | ".join("" if v is None else str(v) for v in r) + " |")
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    h_kpi, kpis = query(conn, "kpis.sql")
    h_w, weather = query(conn, "weather_impact.sql")
    h_top, top = query(conn, "top_problem_stations.sql")
    conn.close()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    last = dict(zip(h_kpi, kpis[-1]))

    md = f"""# Latest KPI report

*Generated automatically by `src/report.py` on {now}. Number of pipeline runs so far: **{len(kpis)}**.*

## Latest run ({last['run_utc']})

| KPI | Value |
|---|---|
| Active stations | {last['active_stations']} |
| KPI 1 - Empty-station rate | {last['kpi1_empty_station_pct']} % |
| KPI 2 - Full-station rate | {last['kpi2_full_station_pct']} % |
| KPI 3 - Fleet availability | {last['kpi3_fleet_availability_pct']} % |
| KPI 4 - E-bike share of parked bikes | {last['kpi4_ebike_share_pct']} % |
| Weather | {last['temperature_c']} °C, {last['precipitation_mm']} mm rain |

## KPI 5 - Weather impact (rain vs dry)

{to_markdown_table(h_w, weather)}

## Top 10 stations that are empty most often

{to_markdown_table(h_top, top)}

## History (last 48 runs)

{to_markdown_table(h_kpi, kpis[-48:])}
"""
    OUT.write_text(md, encoding="utf-8")
    print(f"KPI report written to {OUT} ({len(kpis)} runs)")


if __name__ == "__main__":
    main()
