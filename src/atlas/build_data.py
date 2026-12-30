"""Build the small summary tables behind the Valencia bike atlas (docs/atlas/).

Reads the dbt warehouse (build it first on a frozen dataset) and writes CSVs plus a station GeoJSON.
Everything is descriptive. Times are Madrid local time. Only complete local days are used.

    dbt build --project-dir dbt --profiles-dir dbt --vars '{data_root: data_frozen_60d}'
    python src/atlas/build_data.py
"""
from __future__ import annotations

import argparse
import json
from itertools import permutations
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FIRST_DAY = "2026-10-10"  # first complete day of collection
WALK_M = 400  # straight-line "short walk" (about 5 minutes); real walking distance is longer
MIN_DAYS = 14  # stations with fewer days are left out (same threshold as the segmentation)


def haversine_m(lat1, lon1, lat2, lon2):
    """Straight-line distance in metres (works on numpy arrays)."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * np.arcsin(np.sqrt(a))


def neighbours_within(stations: pd.DataFrame, metres: float) -> pd.DataFrame:
    """All ordered pairs (station_id, other_id, dist_m) of distinct stations closer than `metres`."""
    lat, lon, ids = stations.lat.to_numpy(), stations.lon.to_numpy(), stations.station_id.to_numpy()
    d = haversine_m(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    i, j = np.nonzero((d <= metres) & ~np.eye(len(ids), dtype=bool))
    return pd.DataFrame({"station_id": ids[i], "other_id": ids[j], "dist_m": d[i, j].round(0)})


def kmeans(x: np.ndarray, k: int, seed: int = 1, restarts: int = 25) -> np.ndarray:
    """Plain k-means with restarts, so the atlas needs no extra library. Returns a label per row."""
    rng = np.random.default_rng(seed)
    best, best_cost = None, np.inf
    for _ in range(restarts):
        centres = x[rng.choice(len(x), k, replace=False)]
        for _ in range(100):
            labels = ((x[:, None, :] - centres[None]) ** 2).sum(-1).argmin(1)
            new = np.array([x[labels == c].mean(0) if (labels == c).any() else centres[c] for c in range(k)])
            if np.allclose(new, centres):
                break
            centres = new
        cost = ((x - centres[labels]) ** 2).sum()
        if cost < best_cost:
            best, best_cost = labels, cost
    return best


def matched_agreement(a: np.ndarray, b: np.ndarray, k: int = 4) -> float:
    """Share of items with the same group in two clusterings, after the best relabelling of `b`."""
    return max(float((a == np.array(p)[b]).mean()) for p in permutations(range(k)))


def number_groups(x: np.ndarray, labels: np.ndarray, hours: list) -> np.ndarray:
    """Renumber the four groups so the names used in the figures always land on the right one.

    1 = loses the most between 04:00 and 13:00, 4 = gains the most; of the other two, 2 is the fuller, 3 the emptier.
    """
    centres = np.array([x[labels == c].mean(0) for c in range(4)])
    swing = centres[:, hours.index(13)] - centres[:, hours.index(4)]
    drain, magnet = int(swing.argmin()), int(swing.argmax())
    middle = sorted((c for c in range(4) if c not in (drain, magnet)), key=lambda c: -centres[c].mean())
    number = {drain: 1, middle[0]: 2, middle[1]: 3, magnet: 4}
    return np.array([number[int(c)] for c in labels])


def longest_run(flags: np.ndarray, minutes: np.ndarray, max_step: float = 15.0) -> tuple[int, int]:
    """Longest run of True where consecutive readings are at most `max_step` minutes apart.

    Returns (start_index, end_index) inclusive, or (-1, -1) when there is no True at all.
    """
    best, start = (-1, -1), None
    best_len = -1.0
    for i, flag in enumerate(flags):
        if not flag:
            start = None
            continue
        if start is None or minutes[i] - minutes[i - 1] > max_step:
            start = i
        length = minutes[i] - minutes[start]
        if length > best_len:
            best, best_len = (start, i), length
    return best


def build(db: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db), read_only=True)
    q = lambda sql: con.execute(sql).df()

    def save(df, name, order=None):
        # A fixed row order, so rebuilding from the same freeze gives the same files.
        keys = order or [c for c in ("split", "local_date", "day_type", "station_id", "dow", "hour", "kind") if c in df.columns]
        if keys:
            df = df.sort_values(keys, kind="stable")
        df.to_csv(out / f"{name}.csv", index=False, float_format="%.5g")


    # The last complete Madrid day in the warehouse (so a new freeze needs no code change).
    LAST_DAY = str(con.execute("select max(local_date) from (select local_date from fct_station_snapshot group by 1 "
                               "having count(distinct snapshot_ts) >= 120)").fetchone()[0])
    freeze = (ROOT / "docs" / "freeze.txt").read_text(encoding="utf-8").strip()
    save(pd.DataFrame([{"freeze": freeze, "first_day": FIRST_DAY, "last_day": LAST_DAY}]), "meta")

    # One view used everywhere: installed stations, complete local days only.
    con.execute(f"""
        create temp view s as
        select *, isodow(local_date) as dow, case when isodow(local_date) >= 6 or is_holiday then 'weekend/holiday' else 'weekday' end as day_type
        from fct_station_snapshot
        where is_installed and local_date between date '{FIRST_DAY}' and date '{LAST_DAY}'
    """)

    # --- one row per station --------------------------------------------------------------------
    st = q("""
        select s.station_id, any_value(d.station_name) as station_name, any_value(d.lat) as lat,
               any_value(d.lon) as lon, any_value(d.capacity) as capacity, count(*) as n_snapshots,
               count(distinct local_date) as n_days,
               avg(is_stockout::int) filter (where is_stockout_eligible) as stockout_rate,
               avg(is_blockout::int) filter (where is_blockout_eligible) as blockout_rate,
               avg(bikes) as mean_bikes,
               sum(activity) / count(distinct local_date) as activity_per_day,
               avg(availability) as mean_availability,
               avg(bikes_disabled) as mean_disabled_bikes
        from s join dim_station d using (station_id)
        group by s.station_id
        having count(distinct local_date) >= {MIN_DAYS}
    """.replace("{MIN_DAYS}", str(MIN_DAYS)))
    # Station names in the feed look like '013_SOME_STREET'; make them readable.
    st["name"] = (st.station_name.str.replace(r"^[\d_]+", "", regex=True).str.replace("_", " ")
                  .str.strip().str.title())

    # Morning and evening tide: average change in bikes across a time window, weekdays only.
    tide = q("""
        with h as (
            select station_id, local_date, hour_of_day, avg(bikes) as bikes
            from s where day_type = 'weekday' and hour_of_day in (6, 10, 16, 20)
            group by all)
        select station_id,
               avg(b10 - b06) as morning_change, avg(b20 - b16) as evening_change
        from (
            select station_id, local_date,
                   max(bikes) filter (where hour_of_day = 6) as b06, max(bikes) filter (where hour_of_day = 10) as b10,
                   max(bikes) filter (where hour_of_day = 16) as b16, max(bikes) filter (where hour_of_day = 20) as b20
            from h group by all)
        group by station_id
    """)
    st = st.merge(tide, on="station_id", how="left")

    # Station "personalities": group the weekday 24-hour fill curve (share of docks holding a bike).
    prof = q("""
        select station_id, hour_of_day as hour, avg(availability) as fill
        from s where day_type = 'weekday' and is_renting group by all
    """)
    wide = prof.pivot(index="station_id", columns="hour", values="fill").dropna()
    labels = kmeans(wide.to_numpy(), 4)
    labels = number_groups(wide.to_numpy(), labels, list(wide.columns))
    group = pd.DataFrame({"station_id": wide.index, "cluster": labels})
    st = st.merge(group, on="station_id", how="left")

    # Do the four groups hold up? Re-cluster on separate halves of the weekdays and compare.
    halves = q("""
        with d as (select local_date, dense_rank() over (order by local_date) as n from (select distinct local_date from s where day_type = 'weekday'))
        select station_id, hour_of_day as hour, (n % 2) as odd, (n > (select max(n) / 2 from d)) as late, availability
        from s join d using (local_date) where is_renting
    """)
    checks = []
    for col, label in (("odd", "odd vs even weekdays"), ("late", "first vs second half")):
        w = halves.groupby([col, "station_id", "hour"]).availability.mean()
        a, b = (w.loc[v].unstack().reindex(wide.index).dropna() for v in sorted(w.index.levels[0]))
        common = a.index.intersection(b.index)
        checks.append({"split": label, "stations": len(common),
                       "same_group": matched_agreement(kmeans(a.loc[common].to_numpy(), 4), kmeans(b.loc[common].to_numpy(), 4))})
    save(pd.DataFrame(checks), "cluster_stability")

    # --- is there a bike a short walk away? -----------------------------------------------------
    pairs = neighbours_within(st, WALK_M)
    con.register("pairs", pairs)
    cover = q("""
        with empty as (select station_id, snapshot_ts, hour_of_day from s where is_stockout_eligible and is_stockout),
             nb as (
                select e.station_id, e.snapshot_ts, e.hour_of_day,
                       count(o.station_id) as n_neighbours_reporting,
                       count(o.station_id) filter (where o.bikes > 0 and o.is_renting) as n_with_bikes
                from empty e
                left join pairs p on p.station_id = e.station_id
                left join s o on o.station_id = p.other_id and o.snapshot_ts = e.snapshot_ts
                group by all)
        select station_id, hour_of_day as hour, count(*) as n_empty,
               count(*) filter (where n_with_bikes > 0) as n_covered,
               count(*) filter (where n_neighbours_reporting = 0) as n_isolated
        from nb group by all
    """)
    # Baseline: if stations emptied independently, how often would ALL neighbours be empty too?
    # For each station and hour, multiply the neighbours' own empty shares for that hour.
    rate = q("""select station_id as other_id, hour_of_day as hour, avg(((bikes = 0) or not is_renting)::int) as p_no_bike
                from s group by all""")
    none_nearby = (pairs.merge(rate, on="other_id").groupby(["station_id", "hour"]).p_no_bike.prod()
                   .rename("p_all_empty").reset_index())
    cover = cover.merge(none_nearby, on=["station_id", "hour"], how="left")
    cover["expected_uncovered"] = cover.n_empty * cover.p_all_empty.fillna(1.0)
    by_station = cover.groupby("station_id")[["n_empty", "n_covered", "n_isolated"]].sum()
    st = st.join(by_station, on="station_id")
    st["covered_share"] = st.n_covered / st.n_empty
    st["n_neighbours"] = st.station_id.map(pairs.groupby("station_id").size()).fillna(0).astype(int)
    save(st.drop(columns=["station_name"]), "stations")
    save(cover.groupby("hour")[["n_empty", "n_covered", "n_isolated", "expected_uncovered"]].sum().reset_index(), "nearby_by_hour")
    save(prof.merge(group, on="station_id"), "profiles")

    # --- city-wide rhythms ----------------------------------------------------------------------
    save(q("""
        select station_id, hour_of_day as hour, avg(availability) as fill,
               avg((bikes = 0)::int) as empty_share
        from s where day_type = 'weekday' and is_renting group by all
    """), "station_hour_weekday")

    save(q("""
        select dow, hour_of_day as hour,
               avg(is_stockout::int) filter (where is_stockout_eligible) as stockout_rate,
               avg(is_blockout::int) filter (where is_blockout_eligible) as blockout_rate,
               sum(activity) / count(distinct local_date) as activity_per_day
        from s group by all order by all
    """), "week_hour")

    # City total per snapshot, then averaged. Snapshots missing many stations are dropped.
    con.execute("""
        create temp view city as
        select snapshot_ts, any_value(local_date) as local_date, any_value(hour_of_day) as hour,
               any_value(day_type) as day_type, count(*) as stations, sum(bikes) as bikes_docked,
               sum(bikes_disabled) as bikes_disabled, sum(docks_disabled) as docks_disabled,
               sum((bikes = 0 and is_renting)::int) as empty_stations, sum(activity) as activity
        from s group by snapshot_ts having count(*) >= 265
    """)
    save(q("""select day_type, hour, avg(bikes_docked) as bikes_docked, min(bikes_docked) as lo,
                     max(bikes_docked) as hi, avg(empty_stations) as empty_stations
              from city group by all order by all"""), "city_hour")
    save(q("""select local_date, any_value(day_type) as day_type, avg(bikes_docked) as bikes_docked,
                     avg(empty_stations) as empty_stations, sum(activity) as activity,
                     avg(bikes_disabled) as bikes_disabled, avg(docks_disabled) as docks_disabled,
                     count(*) as snapshots, avg(stations) as stations
              from city group by local_date order by local_date"""), "city_day")

    # --- weather: compare rainy and dry readings in the same weekday/weekend hour ---------------
    save(q("""
        with w as (
            -- average per reading times 6, so an hour with a missing reading is not mistaken for a quiet one
            select c.local_date, c.hour, c.day_type, 6 * avg(c.activity) as activity,
                   max(m.precip_mm) as precip_mm, avg(m.temp_c) as temp_c
            from city c join stg_run_meta m on m.snapshot_ts = c.snapshot_ts
            where m.precip_mm is not null
            group by all having count(*) >= 5)
        select *, activity / avg(activity) over (partition by day_type, hour) as relative_activity from w
    """), "weather_hour")

    # --- large jumps (possible truck moves; there is no truck data) -----------------------------
    save(q("""select station_id, hour_of_day as hour,
                     count(*) filter (where bikes_delta >= 8) as added,
                     count(*) filter (where bikes_delta <= -8) as removed
              from s where abs(bikes_delta) >= 8 group by all"""), "jumps")

    # Stations that say they are open but offer neither a bike nor a free dock.
    save(q("""select station_id, count(*) filter (where bikes = 0 and docks = 0 and is_renting) as n_dead,
                     count(*) as n from s group by station_id having n_dead > 0"""), "dead_stations")

    # City-wide totals, defined exactly as in the service level report (all installed station-time).
    save(q("""select avg(is_stockout::int) filter (where is_stockout_eligible) as stockout_rate,
                     avg(is_blockout::int) filter (where is_blockout_eligible) as blockout_rate from s"""), "totals")

    # --- records --------------------------------------------------------------------------------
    raw = q("""select station_id, snapshot_ts, local_ts,
                      -- raw flags (stuck readings kept, so long spells show); 0 bikes AND 0 docks is a
                      -- dead station, not a record
                      (is_stockout and docks > 0) as empty, (is_blockout and bikes > 0) as is_full
               from s order by station_id, snapshot_ts""")
    raw["minute"] = (raw.snapshot_ts - raw.snapshot_ts.min()).dt.total_seconds() / 60
    rows = []
    for sid, g in raw.groupby("station_id", sort=False):
        for kind, col in (("empty", "empty"), ("full", "is_full")):
            a, b = longest_run(g[col].to_numpy(), g.minute.to_numpy())
            if a >= 0:
                rows.append({"station_id": sid, "kind": kind,
                             "hours": (g.minute.iat[b] - g.minute.iat[a]) / 60,
                             "from_date": str(g.local_ts.iat[a])[:10]})
    save(pd.DataFrame(rows), "streaks", order=["kind", "hours", "station_id"])

    # --- zoomable map (GitHub renders .geojson files) -------------------------------------------
    features = []
    for r in st.sort_values("station_id").itertuples():
        colour = ("#1a9850" if r.stockout_rate < 0.05 else "#fee08b" if r.stockout_rate < 0.10
                  else "#f46d43" if r.stockout_rate < 0.20 else "#a50026")
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(r.lon, 6), round(r.lat, 6)]},
            "properties": {
                "station": f"{r.station_id} {r.name}", "docks": int(r.capacity),
                "empty %": round(100 * r.stockout_rate, 1), "full %": round(100 * r.blockout_rate, 1),
                "bike changes per day": round(r.activity_per_day),
                "marker-color": colour, "marker-size": "small",
            },
        })
    (out.parent / "stations_map.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False), encoding="utf-8")
    con.close()
    print(f"wrote atlas tables to {out} ({len(st)} stations)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "dbt" / "target" / "valenbisi.duckdb")
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "atlas" / "data")
    a = ap.parse_args()
    build(a.db, a.out)
