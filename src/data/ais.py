import duckdb

WANT = {
    "mmsi": ("mmsi",),
    "t": ("basedatetime", "timestamp", "time"),
    "lat": ("lat", "latitude"),
    "lon": ("lon", "longitude"),
    "sog": ("sog",),
    "status": ("status", "navstatus"),
    "type": ("vesseltype", "shiptype"),
    "length": ("length",),
    "draft": ("draft",),
}

def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; install spatial; load spatial")
    return con

def describe(con: duckdb.DuckDBPyConnection, src: str) -> list[tuple[str, str]]:
    return [(r[0], r[1]) for r in con.sql(f"describe select * from {src}").fetchall()]

def pick(cols: list[tuple[str, str]]) -> dict[str, str]:
    types = dict(cols)
    flat = {n.lower().replace("_", ""): n for n in types}
    found = {k: next((f'"{flat[o]}"' for o in opts if o in flat), "") for k, opts in WANT.items()}
    if "geometry" in types:
        geom = "geometry" if "GEOMETRY" in types["geometry"].upper() else "ST_GeomFromWKB(geometry)"
        found["lat"] = found["lat"] or f"ST_Y({geom})"
        found["lon"] = found["lon"] or f"ST_X({geom})"
    missing = [k for k, v in found.items() if not v]
    if missing: raise SystemExit(f"columns not found {missing}, file has {list(types)}")
    return found

def inbox(c: dict[str, str], b: dict[str, float]) -> str:
    return f"{c['lon']} between {b['w']} and {b['e']} and {c['lat']} between {b['s']} and {b['n']}"

def cargo(c: dict[str, str]) -> str:
    return f"try_cast({c['type']} as integer) between 70 and 79"
