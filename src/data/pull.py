import sys
import time
from datetime import date, timedelta
from pathlib import Path

from src.data.ais import cargo, connect, describe, inbox, pick
from src.data.config import END, PORTS, START, URL

OUT = Path("data/raw")

def days(start: date, end: date) -> list[date]:
    return [start + timedelta(n) for n in range((end - start).days + 1)]

def main():
    start, end = (date.fromisoformat(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (START, END)
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()
    first = f"read_parquet('{URL.format(d=start)}')"
    c = pick(describe(con, first))
    cols = ", ".join(f'{c[k]} as "{k}"' for k in c)
    port = " ".join(f"when {inbox(c, b)} then '{name}'" for name, b in PORTS.items())
    for day in days(start, end):
        out = OUT / f"{day}.parquet"
        if out.exists(): continue
        tmp = out.with_suffix(".part")
        began = time.time()
        src = f"read_parquet('{URL.format(d=day)}')"
        con.execute(f"copy (select * from (select {cols}, case {port} end as port from {src} where {cargo(c)}) where port is not null) to '{tmp}' (format parquet)")
        tmp.replace(out)
        rows = con.execute(f"select count(*) from read_parquet('{out}')").fetchone()[0]
        print(day, rows, "rows", round(time.time() - began), "s")
