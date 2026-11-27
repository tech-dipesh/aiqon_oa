import json
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    mean_absolute_error,
    roc_auc_score,
)

from src.data.config import PORTS
from src.model.core import FEATURES, MISS

OUT = Path("data/model")
PARAMS = {"num_leaves": 8, "min_data_in_leaf": 15, "learning_rate": 0.05, "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "seed": 7, "verbose": -1}
ROUNDS = 150

def load():
    ids = " ".join(f"when port = '{p}' then {i}" for i, p in enumerate(PORTS))
    cols = ", ".join(f"cast({f} as double)" for f in FEATURES[:-1])
    rows = duckdb.sql(f"select {cols}, cast(case {ids} end as double), delay_h, congested::int, port, entry, berth from read_parquet('data/features.parquet') order by entry").fetchall()
    c, k = list(zip(*rows)), len(FEATURES)
    return np.array(c[:k], dtype=float).T, np.array(c[k], dtype=float), np.array(c[k + 1], dtype=int), np.array(c[k + 2]), np.array(c[k + 3], dtype="datetime64[us]"), np.array(c[k + 4], dtype="datetime64[us]")

def split(entry, berth):
    n = len(entry)
    a, b = int(n * 0.6), int(n * 0.8)
    i = np.arange(n)
    return i[:a][berth[:a] <= entry[a]], i[a:b][berth[a:b] <= entry[b]], i[b:]

def fit(x, target, **kw):
    return lgb.train({**PARAMS, **kw}, lgb.Dataset(x, target, feature_name=FEATURES), ROUNDS)

def spread(qs, rows):
    return np.sort(np.column_stack([m.predict(rows) for m in qs.values()]), axis=1)

def cost(y, flag) -> int:
    return int(MISS * np.sum((y == 1) & ~flag) + np.sum((y == 0) & flag))

def show(name, y, flag):
    print(f"{name:12}{int(flag.sum()):7}{int(np.sum((y == 1) & ~flag)):7}{int(np.sum((y == 0) & flag)):7}{cost(y, flag):7}")

def mid(v):
    v = v[~np.isnan(v)]
    return float(np.median(v)) if len(v) else None

def main():
    x, delay, y, port, entry, berth = load()
    tr, va, te = split(entry, berth)
    if len(set(y[va])) < 2: raise SystemExit("validation has one class only, pull more days")
    clf = fit(x[tr], y[tr], objective="binary")
    qs = {a: fit(x[tr], delay[tr], objective="quantile", alpha=a) for a in (0.1, 0.5, 0.9)}
    platt = LogisticRegression().fit(clf.predict(x[va], raw_score=True).reshape(-1, 1), y[va])
    prob = lambda rows: platt.predict_proba(clf.predict(x[rows], raw_score=True).reshape(-1, 1))[:, 1]
    cut = min(np.arange(0.05, 0.96, 0.01), key=lambda t: (cost(y[va], prob(va) >= t), -t))
    p, flag = prob(te), prob(te) >= cut
    rule = np.nan_to_num(x[te][:, FEATURES.index("recent_pct")]) >= 50
    sv = spread(qs, x[va])
    widen = max(0.0, float(np.quantile(np.maximum(sv[:, 0] - delay[va], delay[va] - sv[:, 2]), 0.8)))
    q = spread(qs, x[te]) + np.array([-widen, 0, widen])
    print(f"rows {len(y)}  train {len(tr)}  val {len(va)}  test {len(te)}  congested {y[tr].sum()}/{y[va].sum()}/{y[te].sum()}")
    print(f"threshold {cut:.2f} (a miss costs {MISS}x a false alarm)")
    print(f"{'test':12}{'alerts':>7}{'missed':>7}{'false':>7}{'cost':>7}")
    show("never alert", y[te], np.zeros(len(te), bool))
    show("rule 50+", y[te], rule)
    show("model", y[te], flag)
    if 0 < y[te].sum() < len(te): print(f"roc-auc {roc_auc_score(y[te], p):.2f}  pr-auc {average_precision_score(y[te], p):.2f}  brier {brier_score_loss(y[te], p):.3f}")
    print(f"delay MAE {mean_absolute_error(delay[te], q[:, 1]):.2f} h (always normal {mean_absolute_error(delay[te], np.zeros(len(te))):.2f} h), P10-P90 (widened {widen:.1f} h) covers {np.mean((delay[te] >= q[:, 0]) & (delay[te] <= q[:, 2])) * 100:.0f}% (target 80%)")
    print(f"{'port':12}{'rows':>7}{'cong':>7}{'alerts':>7}{'missed':>7}{'MAE h':>7}")
    for name in PORTS:
        m = port[te] == name
        if m.any(): print(f"{name:12}{int(m.sum()):7}{int(y[te][m].sum()):7}{int(flag[m].sum()):7}{int(np.sum((y[te][m] == 1) & ~flag[m])):7}{mean_absolute_error(delay[te][m], q[m, 1]):7.2f}")
    OUT.mkdir(parents=True, exist_ok=True)
    clf.save_model(str(OUT / "clf.txt"))
    for a, m in qs.items(): m.save_model(str(OUT / f"q{round(a * 100)}.txt"))
    ids = {name: i for i, name in enumerate(PORTS)}
    defaults = {name: {f: mid(x[port == name][:, j]) for j, f in enumerate(FEATURES)} | {"port_id": i} for name, i in ids.items()}
    meta = {"features": FEATURES, "ports": ids, "platt": {"a": float(platt.coef_[0][0]), "b": float(platt.intercept_[0])}, "threshold": round(float(cut), 2), "widen": round(widen, 2), "miss_cost": MISS, "defaults": defaults}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))
