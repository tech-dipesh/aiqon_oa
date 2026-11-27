import urllib.request
from pathlib import Path

STATIONS = {"savannah": "41008", "charleston": "41004"}
URL = "https://www.ndbc.noaa.gov/data/historical/stdmet/{s}h2024.txt.gz"
OUT = Path("data/weather")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for port, stn in STATIONS.items():
        urllib.request.urlretrieve(URL.format(s=stn), OUT / f"{port}.txt.gz")
        print(port, stn, "ok")
