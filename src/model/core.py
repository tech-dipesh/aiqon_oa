from pathlib import Path

OUT = Path("data/model")
FEATURES = ["queue_now", "moored_now", "moving_now", "utilization", "arrivals_6h", "arrivals_24h", "recent_pct", "normal_h", "length", "draft", "type", "sog0", "hour", "dow", "wind", "gust", "wave", "port_id"]
MISS = 3

def confidence(p: float) -> tuple[float, str]:
    score = round(2 * abs(p - 0.5), 2)
    return score, "low" if score < 0.3 else "medium" if score < 0.6 else "high"
