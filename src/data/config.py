from datetime import date

URL = "https://ocmgeodatastor1.blob.core.windows.net/marinecadastre/ais2024/ais-{d}.parquet"
PORTS = {
    "savannah": {"w": -81.20, "s": 31.85, "e": -80.75, "n": 32.20},
    "charleston": {"w": -80.05, "s": 32.55, "e": -79.55, "n": 32.98},
    "wilmington": {"w": -78.10, "s": 33.70, "e": -77.75, "n": 34.30},
}
START, END = date(2024, 1, 1), date(2024, 6, 30)
