import json
from functools import cache

import lightgbm as lgb
import numpy as np

from src.model.core import OUT, confidence
from src.model.explain import explain

FORM = ("queue_now", "arrivals_24h", "utilization", "wind", "wave")

@cache
def model():
    meta = json.loads((OUT / "meta.json").read_text())
    return meta, {k: lgb.Booster(model_file=str(OUT / f"{k}.txt")) for k in ("clf", "q10", "q50", "q90")}

def defaults() -> dict:
    meta, _ = model()
    return {port: {f: row[f] for f in FORM} for port, row in meta["defaults"].items()}

def predict(port: str, given: dict) -> dict:
    meta, b = model()
    row = {**meta["defaults"][port], **given}
    x = np.array([[np.nan if row[f] is None else row[f] for f in meta["features"]]], dtype=float)
    p = float(1 / (1 + np.exp(-(meta["platt"]["a"] * b["clf"].predict(x, raw_score=True)[0] + meta["platt"]["b"]))))
    spread = np.sort([b[k].predict(x)[0] for k in ("q10", "q50", "q90")]) + np.array([-meta["widen"], 0, meta["widen"]])
    low, mid, high = (round(max(0.0, row["normal_h"] + float(v)), 1) for v in spread)
    alert = p >= meta["threshold"]
    factors, action = explain(meta["features"], x[0], b["clf"].predict(x, pred_contrib=True)[0], alert)
    score, level = confidence(p)
    return {"port": port, "probability": round(p, 2), "alert": bool(alert), "confidence": {"score": score, "level": level}, "congestion_pct": round(100 * float(spread[1]) / row["normal_h"]), "wait_h": {"low": low, "mid": mid, "high": high}, "factors": factors, "action": action}
