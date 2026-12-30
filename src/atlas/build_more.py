"""Summary tables for part 2 of the atlas: change over time, Christmas, and station close-ups.

Run after build_data.py (it reads the station types from there).

    python src/atlas/build_more.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FIRST_DAY = "2026-10-10"
# The comparison windows for Christmas. The baseline is four ordinary weeks before the December holidays.
BASE_FROM, BASE_TO = "2026-11-09", "2026-12-04"
XMAS_FROM = "2026-12-23"
XMAS_DAY = "2026-12-25"
PERIODS = ["Ordinary weekdays", "Ordinary weekends", "Christmas week weekdays", "Christmas Day"]


def period_of(day: pd.Timestamp, last_day: pd.Timestamp) -> str | None:
    """Which comparison window a calendar day belongs to (None = in neither)."""
    if day == pd.Timestamp(XMAS_DAY):
        return "Christmas Day"
    if pd.Timestamp(XMAS_FROM) <= day <= last_day:
        return "Christmas week weekdays" if day.weekday() < 5 else None
    if pd.Timestamp(BASE_FROM) <= day <= pd.Timestamp(BASE_TO):
        return "Ordinary weekdays" if day.weekday() < 5 else "Ordinary weekends"
    return None


def build(db: Path, data: Path) -> None:
    con = duckdb.connect(str(db), read_only=True)
    q = lambda sql: con.execute(sql).df()
    types = pd.read_csv(data / "stations.csv")[["station_id", "cluster"]]
    con.register("types", types)

    def save(df: pd.DataFrame, name: str, keys: list[str]) -> None:
        df.sort_values(keys, kind="stable").to_csv(data / f"{name}.csv", index=False, float_format="%.5g")

    last_day = pd.Timestamp(con.execute(
        "select max(local_date) from (select local_date from fct_station_snapshot group by 1 "
        "having count(distinct snapshot_ts) >= 120)").fetchone()[0])
    con.execute(f"""
        create temp view s as
        select f.*, case when isodow(local_date) >= 6 or is_holiday then 'weekend/holiday' else 'weekday' end as day_type
        from fct_station_snapshot f join types using (station_id)
        where is_installed and local_date between date '{FIRST_DAY}' and date '{last_day.date()}'
    """)

    days = pd.DataFrame({"local_date": pd.date_range(FIRST_DAY, last_day)})
    days["period"] = [period_of(d, last_day) for d in days.local_date]
    con.register("periods", days.dropna().assign(local_date=lambda d: d.local_date.dt.date))

    # City totals per reading. "movement" = sum of changes; readings missing many stations are dropped.
    con.execute("""
        create temp view city as
        select snapshot_ts, any_value(local_date) as local_date, any_value(hour_of_day) as hour,
               any_value(day_type) as day_type, count(*) as stations, sum(activity) as movement,
               count(*) filter (where is_stockout_eligible) as n_out, count(*) filter (where is_stockout_eligible and is_stockout) as out_,
               count(*) filter (where is_blockout_eligible) as n_block, count(*) filter (where is_blockout_eligible and is_blockout) as block_,
               sum(bikes) as bikes, sum(bikes_disabled) as bikes_disabled
        from s group by snapshot_ts having count(*) >= 265
    """)

    # --- one row per day: per-reading average times 144, so missing readings do not look like quiet days
    cal = q("""
        select local_date, 144 * avg(movement) as movement, sum(out_) / sum(n_out) as stockout_rate,
               sum(block_) / sum(n_block) as blockout_rate, avg(bikes_disabled) as bikes_disabled,
               count(*) as readings
        from city group by local_date having count(*) >= 120
    """)
    weather = q("""
        select cast(timezone('Europe/Madrid', snapshot_ts) as date) as local_date,
               count(distinct hour(timezone('Europe/Madrid', snapshot_ts))) filter (where precip_mm > 0) as rain_hours,
               avg(temp_c) as temp_c
        from stg_run_meta group by 1
    """)
    hol = q("select holiday_date as local_date, holiday_name from holidays")
    cal = cal.merge(weather, on="local_date", how="left").merge(hol, on="local_date", how="left")
    save(cal, "calendar", ["local_date"])

    # --- Christmas versus ordinary days ----------------------------------------------------------
    save(q("""
        select p.period, c.hour, 6 * avg(c.movement) as movement, sum(c.out_) / sum(c.n_out) as stockout_rate,
               sum(c.block_) / sum(c.n_block) as blockout_rate, count(distinct c.local_date) as days
        from city c join periods p using (local_date) group by all
    """), "christmas_hour", ["period", "hour"])
    save(q("""
        select p.period, s.station_id, 144 * avg(s.activity) as movement_per_day, avg(s.availability) as fill,
               count(distinct s.local_date) as days
        from s join periods p using (local_date)
        where not s.is_dead  -- a broken station is not a quiet one
        group by all
    """), "christmas_station", ["period", "station_id"])

    # --- full weeks, Monday to Sunday -------------------------------------------------------------
    cal["week"] = pd.to_datetime(cal.local_date) - pd.to_timedelta(pd.to_datetime(cal.local_date).dt.dayofweek, unit="D")
    weekly = cal.groupby("week").agg(days=("local_date", "size"), movement=("movement", "mean"),
                                     stockout_rate=("stockout_rate", "mean"), blockout_rate=("blockout_rate", "mean"),
                                     bikes_disabled=("bikes_disabled", "mean"), temp_c=("temp_c", "mean"),
                                     rain_hours=("rain_hours", "sum")).reset_index()
    save(weekly[weekly.days == 7], "weekly", ["week"])

    # --- where the bikes are: average bikes in racks by station type ------------------------------
    save(q("""
        with t as (select snapshot_ts, any_value(day_type) as day_type, any_value(hour_of_day) as hour, cluster,
                          sum(bikes) as bikes
                   from s join types using (station_id)
                   where snapshot_ts in (select snapshot_ts from city)
                   group by snapshot_ts, cluster)
        select day_type, hour, cluster, avg(bikes) as bikes from t group by all
    """), "type_bikes", ["day_type", "cluster", "hour"])

    # --- close-up of each station's day -------------------------------------------------------------
    save(q("""
        select station_id, day_type, hour_of_day as hour,
               avg(is_stockout::int) filter (where is_stockout_eligible) as stockout_rate,
               avg(is_blockout::int) filter (where is_blockout_eligible) as blockout_rate,
               avg(availability) as fill
        from s group by all
    """), "station_day", ["station_id", "day_type", "hour"])
    con.close()
    print(f"wrote part 2 tables to {data}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "dbt" / "target" / "valenbisi.duckdb")
    ap.add_argument("--data", type=Path, default=ROOT / "docs" / "atlas" / "data")
    a = ap.parse_args()
    build(a.db, a.data)
