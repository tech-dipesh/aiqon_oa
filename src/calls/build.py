import sys

import duckdb

from src.data.config import NAMES
from src.data.days import span

CELL = 0.005
SLOW = 0.5
MOVING = 3
STAY = 60
HOLE = 30
GAP = 6
MINSHIPS = 3
MINPRIOR = 10
DAYS = 30
CONG = 50

def main():
    start, end = sys.argv[1:3] if len(sys.argv) > 2 else span()
    print("days", start, "to", end)
    con = duckdb.connect()
    con.execute(f"""create table pts as
        select mmsi, t, lat, lon, sog, try_cast(status as integer) as status, try_cast(type as integer) as type,
            nullif(length, 0) as length, nullif(draft, 0) as draft, port,
            cast(floor(lat / {CELL}) as int) as ci, cast(floor(lon / {CELL}) as int) as cj
        from read_parquet('data/raw/*.parquet')
        where mmsi between 200000000 and 799999999 and port in ({NAMES}) and t >= '{start}' and t < date '{end}' + 1""")
    con.execute(f"""create table zones as
        select port, ci, cj, count(*) as pts, count(distinct mmsi) as ships from pts where sog < {SLOW}
        group by all
        having count(distinct mmsi) >= {MINSHIPS} and count(*) >= {STAY}
            and count(*) filter (where status = 5) > count(*) filter (where status = 1)""")
    con.execute(f"""create table stays as
        with z as (
            select p.mmsi, p.port, p.t, p.status, lag(p.t) over (partition by p.mmsi, p.port order by p.t) as prev
            from pts p join zones using (port, ci, cj) where p.sog < {SLOW}),
        g as (
            select *, sum((prev is null or t - prev > interval {HOLE} minute)::int) over (partition by mmsi, port order by t) as n from z)
        select mmsi, port, min(t) as start, round(count(*) filter (where status = 5) / count(*), 2) as moored
        from g group by mmsi, port, n having max(t) - min(t) >= interval {STAY} minute""")
    con.execute(f"""create table visits as
        with g as (select *, lag(t) over (partition by mmsi, port order by t) as prev from pts),
        v as (select *, sum((prev is null or t - prev > interval {GAP} hour)::int) over (partition by mmsi, port order by t) as n from g)
        select mmsi, port, min(t) as entry, max(t) as ended, arg_min(sog, t) as sog0,
            median(length) as length, median(draft) as draft, mode(type) as type
        from v group by mmsi, port, n""")
    con.execute(f"""create table calls as
        select v.mmsi, v.port, v.entry, min(s.start) as berth, arg_min(s.moored, s.start) as moored,
            any_value(v.length) as length, any_value(v.draft) as draft, any_value(v.type) as type
        from visits v join stays s on s.mmsi = v.mmsi and s.port = v.port and s.start between v.entry and v.ended
        where v.sog0 >= {MOVING} and v.entry > (select min(t) from pts) + interval {GAP} hour
        group by v.mmsi, v.port, v.entry""")
    con.execute(f"""create table done as
        with c as (select *, date_diff('second', entry, berth) / 3600.0 as transit_h from calls),
        base as (
            select c.*, (select case when count(*) >= {MINPRIOR} then median(d.transit_h) end from c d
                where d.port = c.port and d.berth < c.entry and d.berth >= c.entry - interval {DAYS} day) as normal_h
            from c)
        select mmsi, port, entry, berth, round(transit_h, 2) as transit_h, round(normal_h, 2) as normal_h,
            round(transit_h - normal_h, 2) as delay_h, round(100 * (transit_h - normal_h) / normal_h, 1) as congestion_pct,
            100 * (transit_h - normal_h) / normal_h >= {CONG} as congested, moored, length, draft, type
        from base where normal_h is not null order by entry""")
    con.execute("copy done to 'data/calls.parquet' (format parquet)")
    con.execute("copy zones to 'data/zones.parquet' (format parquet)")
    con.execute("copy visits to 'data/visits.parquet' (format parquet)")
    visits, berthed, labelled = (con.sql(f"select count(*) from {t}").fetchall()[0][0] for t in ("visits", "calls", "done"))
    print("visits", visits, "berthed", berthed, "labelled", labelled)
    con.sql("select port, count(*) as zones from zones group by 1 order by 1").show()
    con.sql("select port, count(*) as calls, round(median(transit_h), 1) as median_h, round(max(transit_h)) as max_h, round(100 * avg(congested::int)) as pct_congested, round(avg(moored), 2) as moored from done group by 1 order by 1").show()
