import gzip
import sys
from datetime import datetime
from pathlib import Path

import duckdb

from src.calls.build import CELL, MOVING, SLOW
from src.data.config import NAMES
from src.data.days import span

BIN = 10
WARM = 7
MAXROWS = 1000
STALE = 180

def num(s: str) -> float | None:
    return None if s == "MM" or float(s) >= 90 else float(s)

def weather(con: duckdb.DuckDBPyConnection):
    con.execute("create table wx(port varchar, t timestamp, wind double, gust double, wave double)")
    for path in sorted(Path("data/weather").glob("*.txt.gz")):
        with gzip.open(path, "rt") as f:
            rows = [line.split() for line in f if not line.startswith("#")]
        con.executemany("insert into wx values (?, ?, ?, ?, ?)", [(path.name.split(".")[0], datetime(*map(int, r[:5])), num(r[6]), num(r[7]), num(r[8])) for r in rows])

def main():
    start, end = sys.argv[1:3] if len(sys.argv) > 2 else span()
    print("days", start, "to", end)
    con = duckdb.connect()
    con.execute(f"""create table pts as
        select mmsi, t, sog, port, cast(floor(lat / {CELL}) as int) as ci, cast(floor(lon / {CELL}) as int) as cj
        from read_parquet('data/raw/*.parquet')
        where mmsi between 200000000 and 799999999 and port in ({NAMES}) and t >= '{start}' and t < date '{end}' + 1""")
    for name in ("zones", "visits", "calls"):
        con.execute(f"create table {name} as select * from read_parquet('data/{name}.parquet')")
    weather(con)
    con.execute(f"""create table snap as
        with last as (
            select port, time_bucket(interval {BIN} minute, t) as bin, mmsi,
                arg_max(sog, t) as sog, arg_max(ci, t) as ci, arg_max(cj, t) as cj
            from pts group by port, bin, mmsi)
        select l.port, l.bin,
            count(*) filter (where l.sog < {SLOW} and z.ci is not null) as moored,
            count(*) filter (where l.sog < {SLOW} and z.ci is null) as waiting,
            count(*) filter (where l.sog >= {SLOW}) as moving
        from last l left join zones z on z.port = l.port and z.ci = l.ci and z.cj = l.cj
        group by l.port, l.bin""")
    con.execute(f"""create table feats as
        with c as (
            select calls.*, v.sog0, time_bucket(interval {BIN} minute, calls.entry) - interval {BIN} minute as pb,
                timezone('America/New_York', timezone('UTC', calls.entry)) as lt
            from calls join visits v using (mmsi, port, entry)
            where calls.entry >= (select min(t) from pts) + interval {WARM} day)
        select c.mmsi, c.port, c.entry, c.berth, c.transit_h, c.normal_h, c.delay_h, c.congestion_pct, c.congested,
            coalesce(s.waiting, 0) as queue_now, coalesce(s.moored, 0) as moored_now, coalesce(s.moving, 0) as moving_now,
            round(coalesce(s.moored, 0) / greatest((select max(m.moored) from snap m where m.port = c.port and m.bin <= c.pb and m.bin > c.entry - interval 30 day), 1), 2) as utilization,
            (select count(*) from visits a where a.port = c.port and a.sog0 >= {MOVING} and a.entry < c.entry and a.entry >= c.entry - interval 6 hour) as arrivals_6h,
            (select count(*) from visits a where a.port = c.port and a.sog0 >= {MOVING} and a.entry < c.entry and a.entry >= c.entry - interval 24 hour) as arrivals_24h,
            (select median(d.congestion_pct) from calls d where d.port = c.port and d.berth < c.entry and d.berth >= c.entry - interval 24 hour) as recent_pct,
            c.length, c.draft, c.type, c.sog0, hour(c.lt) as hour, dayofweek(c.lt) as dow
        from c left join snap s on s.port = c.port and s.bin = c.pb""")
    con.execute(f"""create table joined as
        select f.*, case when date_diff('minute', w.t, f.entry) <= {STALE} then w.wind end as wind,
            case when date_diff('minute', w.t, f.entry) <= {STALE} then w.gust end as gust,
            case when date_diff('minute', w.t, f.entry) <= {STALE} then w.wave end as wave
        from feats f asof left join wx w on f.port = w.port and f.entry >= w.t""")
    rows = con.sql("select count(*) from joined").fetchall()[0][0]
    stride = max(1, -(-rows // MAXROWS))
    con.execute(f"create table out as select * exclude(rn) from (select *, row_number() over (order by entry) as rn from joined) where (rn - 1) % {stride} = 0")
    con.execute("copy out to 'data/features.parquet' (format parquet)")
    con.sql("select port, count(*) as rows, round(100 * avg(congested::int)) as pct_congested, round(100 * avg((wind is null)::int)) as no_wind, round(100 * avg((wave is null)::int)) as no_wave, round(100 * avg((draft is null)::int)) as no_draft, round(100 * avg((recent_pct is null)::int)) as no_recent from out group by 1 order by 1").show()
    con.sql("select port, round(corr(queue_now, delay_h), 2) as queue, round(corr(arrivals_24h, delay_h), 2) as arrivals, round(corr(utilization, delay_h), 2) as util, round(corr(recent_pct, delay_h), 2) as recent, round(corr(wave, delay_h), 2) as wave from out group by 1 order by 1").show()
