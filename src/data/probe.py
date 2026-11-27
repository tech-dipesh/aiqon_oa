import sys

from src.data.ais import cargo, connect, describe, inbox, pick
from src.data.config import PORTS, URL


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else "2024-03-15"
    con = connect()
    src = f"read_parquet('{URL.format(d=day)}')"
    cols = describe(con, src)
    print([n for n, _ in cols], dict(cols).get("geometry"))
    c = pick(cols)
    con.sql(f"select count(*) as points, count(distinct {c['mmsi']}) as vessels, min({c['t']}) as first, max({c['t']}) as last from {src}").show()
    con.sql(f"select {c['lat']} as lat, {c['lon']} as lon from {src} limit 3").show()
    con.sql(f"select {c['type']} as code, count(*) as n from {src} group by 1 order by 2 desc limit 10").show()
    for name, b in PORTS.items():
        n, v = con.execute(f"select count(*), count(distinct {c['mmsi']}) from {src} where {cargo(c)} and {inbox(c, b)}").fetchone()
        print(name, n, "points", v, "cargo vessels")
