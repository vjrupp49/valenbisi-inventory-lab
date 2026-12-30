# Dataset card: frozen datasets

Four freezes so far. The current results use the fourth; the earlier ones are kept for comparison.

| Tag (on the `data` branch) | Through | Full days | Commit |
|---|---|---|---|
| `data-freeze-2026-12-29` (current) | 2026-12-29 23:50 UTC | 81 complete Madrid-local days (Oct 10 to Dec 29), includes Christmas | `30d1e5f6d49976aa29a860ea0011085a3df0d282` |
| `data-freeze-2026-12-10` (third) | 2026-12-10 23:50 UTC | 62 complete Madrid-local days (Oct 10 to Dec 10) | `4a603d04281fcf73096b8cd9765205281bf6702b` |
| `data-freeze-2026-11-11` (second) | 2026-11-11 23:50 UTC | 33 complete Madrid-local days (Oct 10 to Nov 11); includes the Oct 25 clock change | `7d39358d15e60f59a56514666454026fc6e77b78` |
| `data-freeze-2026-10-24` (first) | 2026-10-24 23:50 UTC | 15 complete UTC days | `07374474a378d98f615c302dc51a87150732a8fa` |

The third freeze has 2,472,344 station rows in 8,919 snapshots across 279 ids (audit check A1); one of them, 299, is an operator lab station in Madrid and is removed in the models (`dbt/seeds/excluded_stations.csv`).
Recreate it: `git -C data_repo worktree add ../data_frozen_60d data-freeze-2026-12-10`.

The second freeze has 1,314,403 station rows in 4,748 snapshots across 278 stations (audit check A1). Results from the first freeze are archived in `docs/archive/freeze-2026-10-24/`.
Recreate the second: `git -C data_repo worktree add ../data_frozen_30d data-freeze-2026-11-11` (ignored by git).

## Details of the first freeze (`data-freeze-2026-10-24`)

Purpose: a fixed copy of the collected data, so every result in this project can be re-created exactly,
even though collection keeps running and the live `data` branch keeps growing.

| Item | Value |
|---|---|
| Git tag (on the `data` branch) | `data-freeze-2026-10-24` |
| Commit | `07374474a378d98f615c302dc51a87150732a8fa` (message: `data: 2026-10-24T23:50Z`) |
| Contents | every snapshot taken from 2026-10-09 05:58 UTC through 2026-10-24 23:50 UTC |
| Snapshots / station rows / stations | 2,168 / 599,742 / 277 (from audit check A1) |
| Why this cutoff | ends on a whole UTC day, and stops before Spain's clock change on 2026-10-25 |
| Full days | 15 complete UTC days (Oct 10 to Oct 24); Oct 9 is partial and was collected before the reliable timer |
| Collection continues? | Yes. Nothing here stops or changes the collector. The freeze is only a labelled copy. |

## Recreate it
```bash
git -C data_repo fetch --tags
git -C data_repo worktree add ../data_frozen data-freeze-2026-10-24
```
`data_frozen/` is ignored by git (it is data, not source). Run the audit or models against it with `--data data_frozen`
(audit) or `--vars '{data_root: data_frozen}'` (dbt).

## Sources and licences
- Valenbisi GBFS v3 feeds via the JCDecaux Open Licence (station status and station information).
- Open-Meteo current weather for Valencia, CC BY 4.0.

## Tables
| Table | Grain | Notes |
|---|---|---|
| `station_status/` | station x snapshot | bike and dock counts, disabled counts, flags, `last_reported` |
| `run_meta/` | collector run | success, feed age, weather |
| `station_information/` | station x day | name, location, capacity |

## Known problems in this dataset
See [data_integrity_report.md](data_integrity_report.md). The most important: `last_reported` is not a usable
freshness signal, and the period is only two autumn months.

## Later datasets
New freezes get their own tag (next: about 2027-01-09). Never move or reuse an existing tag.
