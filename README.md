# Valenbisi Inventory Lab

![ingest](https://github.com/vjrupp49/valenbisi-inventory-lab/actions/workflows/ingest.yml/badge.svg) ![ci](https://github.com/vjrupp49/valenbisi-inventory-lab/actions/workflows/ci.yml/badge.svg)

**How do a city's shared bikes move, where do they run out, and can that be predicted?** This project has collected Valencia's live bike-share feed every 10 minutes since October 2026 and turned it into a map-filled atlas, plus a forecasting and rebalancing study.

[![A weekday in Valencia: every station, hour by hour](docs/atlas/figures/day_in_valencia.svg)](docs/atlas/README.md)

## ▶ [Explore the Valencia bike atlas](docs/atlas/README.md)  ·  [Part 2: over time and up close](docs/atlas/part2.md)
Maps, daily rhythms, four kinds of station, rain, records, and a [clickable city map](docs/atlas/stations_map.geojson). A few of the things in it:

| | |
|---|---|
| [![Where bikes go in the morning](docs/atlas/figures/00_hero.png)](docs/atlas/README.md#4-the-morning-tide) | [![Four kinds of station](docs/atlas/figures/03_personalities.png)](docs/atlas/README.md#3-four-kinds-of-station) |
| [![The shape of a week](docs/atlas/figures/06_week.png)](docs/atlas/README.md#5-the-shape-of-a-week) | [![Trucks or commuters?](docs/atlas/figures/11_jumps.png)](docs/atlas/README.md#10-trucks-or-commuters) |

- Over Christmas week the 8 a.m. rush fell by more than half, and movement at university stations fell 80 to 95% ([part 2](docs/atlas/part2.md)).
- The busiest third of stations see half of all bike movement.
- When a station is empty, another within 400 m has a bike 90% of the time.
- Rain goes with about a third less movement, though two months of data leave that very uncertain.
- The 8 a.m. surges that look like delivery trucks are mostly at the places people commute to.

[![Every station's weekday, one line each](docs/atlas/figures/16_fingerprints.png)](docs/atlas/part2.md#every-station-at-once)

## The analysis underneath

**What if a city's bike stations were treated like warehouse inventory?** Bikes are stock, an empty station is a stockout, a full station is a blockout, and the trucks that move bikes are replenishment. This project collects Valencia's live bike-share feed every 10 minutes, models it in SQL (DuckDB + dbt), measures service level, forecasts stockouts, and simulates whether forecasting would improve rebalancing.

**New here? Read the [one-page case study](docs/case_study.md)** (5 minutes). Everything below is produced by scripts in this repo from real collected data.

## The results in 30 seconds
| Question | Answer |
|---|---|
| How bad is service? | Stations are **empty about 12% of the time** and full about 6%, with a strong daily pattern. 23 of 275 stations are empty at least a quarter of the time. |
| Can empty stations be forecast? | **Yes, one hour ahead:** AUC 0.94, and 17.3% better Brier score than the best simple baseline (95% interval 16.8% to 17.8%). The edge fades by 3 hours and is gone by 6. |
| Would forecasts improve rebalancing? | **Only a little.** In a simulation, planning with a 3-hour forecast beats simply reacting to current counts by about 33 lost pickups a day (95% interval 27 to 38), about 1.5%. **The number of trucks matters far more than forecast quality.** |
| What was surprising about the data? | The feed's `last_reported` timestamp looks like a freshness flag but is not: it changed in only 3.3% of the intervals where bike counts changed. Using it would have discarded 93% of readings, so freshness is judged by how long a count has been frozen. |

![Empty and full stations by hour of day](docs/figures/hourly_service_level.png)

![Forecast accuracy by horizon](docs/figures/forecast_brier.png)

![Simulation: forecast-driven versus reactive rebalancing](docs/figures/simulation_vs_reactive.png)

### Honest limits
- **81 complete days, one autumn and early winter.** One Christmas and no spring or summer; collection continues and the analysis is re-run at each freeze (15 days, 33, 62, now 81; next at about 90). The headline findings held across all four; the size of the simulation effects did not.
- **The simulation compares strategies; it does not measure real savings.** It understates how often stations are empty (7.8% simulated against 11.6% real), and the truck budget is an assumption.
- **No trip or truck data.** Activity is inferred from changes in bike counts, a lower bound on true trips.
- Stockouts shorter than the 10-minute sampling can be missed, so rates are lower bounds.

## Where to look
| If you want... | Read |
|---|---|
| Maps and charts | [Valencia bike atlas](docs/atlas/README.md) |
| The story in one page | [docs/case_study.md](docs/case_study.md) |
| How I'd explain it in an interview | [docs/interview_script.md](docs/interview_script.md) |
| Findings, one per analysis | [data audit](docs/data_integrity_report.md) · [service level](docs/service_level_findings.md) · [segmentation](docs/segmentation_findings.md) · [forecast](docs/forecast_findings.md) · [simulation](docs/simulation_findings.md) |
| Methods and definitions | [methodology](docs/methodology.md) · [analysis charter](docs/analysis_charter.md) · [dataset card](docs/dataset_card.md) |
| The code | `src/ingest.py` (collector) · `dbt/` (SQL models and tests) · `src/atlas/` · `src/forecast/` · `src/simulate/` · `dashboard/` (Shiny, local) |
| Run it yourself | [docs/reproducing.md](docs/reproducing.md) |
| Project status and roadmap | [docs/master_timeline.md](docs/master_timeline.md) |

## How it works
```mermaid
flowchart LR
    A[Valenbisi feed<br/>GBFS v3] --> C[GitHub Actions<br/>every 10 min]
    W[Open-Meteo<br/>weather] --> C
    T[Cloudflare Worker<br/>timer] --> C
    C --> D[(Parquet snapshots<br/>on the data branch)]
    D --> M[DuckDB + dbt<br/>staging, facts, KPI marts]
    M --> F[Forecast<br/>rolling-origin backtest]
    M --> S[Simulation<br/>rebalancing policies]
    M --> B[Shiny dashboard]
    M --> V[Atlas<br/>maps and charts]
```
- **Collection:** a small Python collector stores one parquet file per snapshot. A daily health check raises an issue if collection stalls.
- **Modelling:** dbt models with data tests (no negative counts, capacity arithmetic, no long gaps, and more). CI builds them on a small synthetic sample.
- **Reproducibility:** results come from a frozen, tagged copy of the data (`data-freeze-2026-12-29`), while collection continues on the live branch.
- **Quality rules:** 58 automated tests; no number appears in a document unless a script produced it.

## Data and attribution
Station data: Valenbisi / JCDecaux, JCDecaux Open Licence. Weather: Open-Meteo.com (CC BY 4.0). Code: MIT.
