from datetime import date, timedelta
from pathlib import Path


def span() -> tuple[str, str]:
    found = sorted(date.fromisoformat(p.stem) for p in Path("data/raw").glob("*.parquet"))
    best = run = [found[0]]
    for day in found[1:]:
        run = run + [day] if day - run[-1] == timedelta(1) else [day]
        best = max(best, run, key=len)
    return str(best[0]), str(best[-1])
