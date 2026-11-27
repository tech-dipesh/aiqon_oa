import numpy as np

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
TEXT = {
    "queue_now": "{v:.0f} vessel{s} already waiting outside the berths",
    "moored_now": "{v:.0f} vessel{s} at berth right now",
    "moving_now": "{v:.0f} vessel{s} moving in the port area",
    "utilization": "berths are {v:.0%} full against their recent peak",
    "arrivals_6h": "{v:.0f} vessel{s} arrived in the last 6 hours",
    "arrivals_24h": "{v:.0f} vessel{s} arrived in the last 24 hours",
    "recent_pct": "recent calls ran {v:+.0f}% against normal",
    "normal_h": "this port's normal wait is {v:.1f} h",
    "length": "a vessel {v:.0f} m long",
    "draft": "a draft of {v:.1f} m",
    "type": "cargo type code {v:.0f}",
    "sog0": "an approach speed of {v:.1f} knots",
    "hour": "arrival around {v:.0f}:00 local time",
    "dow": "arrival on a {day}",
    "wind": "wind at {v:.1f} m/s",
    "gust": "gusts at {v:.1f} m/s",
    "wave": "waves of {v:.1f} m",
}
BUSY = "Berths are busy. Check berth availability before the vessel sails in."
BUNCH = "Several vessels are arriving together. Consider shifting the arrival time to avoid the bunching."
WEATHER = "Weather may slow pilots and tugs. Check the pilot boarding window."
ACTION = {
    "queue_now": "Expect holding outside the port. Ask the agent to reconfirm the berth slot and warn the consignee.",
    "moored_now": BUSY,
    "utilization": BUSY,
    "arrivals_6h": BUNCH,
    "arrivals_24h": BUNCH,
    "recent_pct": "The port has been running slow lately. Plan for the delay range, not the normal time.",
    "wind": WEATHER,
    "gust": WEATHER,
    "wave": WEATHER,
}

def explain(features: list[str], row: np.ndarray, contrib: np.ndarray, alert: bool) -> tuple[list[dict], str]:
    ranked = sorted((j for j, f in enumerate(features) if f in TEXT and not np.isnan(row[j])), key=lambda j: -abs(contrib[j]))[:3]
    factors = [{"feature": features[j], "effect": "up" if contrib[j] > 0 else "down", "text": TEXT[features[j]].format(v=row[j], day=DAYS[int(row[j]) % 7], s="" if round(row[j]) == 1 else "s")} for j in ranked]
    up = next((f["feature"] for f in factors if f["effect"] == "up"), "")
    if not alert: return factors, "Normal wait expected. No action needed."
    return factors, ACTION.get(up, "Plan for the delay range shown.")
