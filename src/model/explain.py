import numpy as np

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
TEXT = {
    "queue_now": "{v:.0f} ship{s} waiting",
    "moored_now": "{v:.0f} ship{s} at berth",
    "moving_now": "{v:.0f} ship{s} moving nearby",
    "utilization": "berths are {v:.0%} full",
    "arrivals_6h": "{v:.0f} ship{s} came in the last 6 hours",
    "arrivals_24h": "{v:.0f} ship{s} came in the last day",
    "recent_pct": "recent waits were {v:+.0f}% against normal",
    "normal_h": "normal wait here is {v:.1f} hours",
    "length": "a ship {v:.0f} m long",
    "draft": "a ship with a {v:.1f} m draft",
    "type": "cargo type {v:.0f}",
    "sog0": "arriving at {v:.1f} knots",
    "hour": "arriving around {v:.0f}:00",
    "dow": "arriving on a {day}",
    "wind": "wind at {v:.1f} m/s",
    "gust": "gusts at {v:.1f} m/s",
    "wave": "waves of {v:.1f} m",
}
BUSY = "Berths are busy. Check the berth before the ship arrives."
BUNCH = "Many ships are arriving together. Try a different arrival time."
WEATHER = "Bad weather may slow the ship. Check the pilot time."
ACTION = {
    "queue_now": "Expect a delay. Ask the agent to confirm the berth.",
    "moored_now": BUSY,
    "utilization": BUSY,
    "arrivals_6h": BUNCH,
    "arrivals_24h": BUNCH,
    "recent_pct": "The port is running slow. Plan for the longer wait.",
    "wind": WEATHER,
    "gust": WEATHER,
    "wave": WEATHER,
}

def explain(features: list[str], row: np.ndarray, contrib: np.ndarray, alert: bool) -> tuple[list[dict], str]:
    ranked = sorted((j for j, f in enumerate(features) if f in TEXT and not np.isnan(row[j])), key=lambda j: -abs(contrib[j]))[:3]
    factors = [{"feature": features[j], "effect": "up" if contrib[j] > 0 else "down", "text": TEXT[features[j]].format(v=row[j], day=DAYS[int(row[j]) % 7], s="" if round(row[j]) == 1 else "s")} for j in ranked]
    up = next((f["feature"] for f in factors if f["effect"] == "up"), "")
    if not alert: return factors, "Normal wait expected. Nothing to do."
    return factors, ACTION.get(up, "Plan for the longer wait.")
