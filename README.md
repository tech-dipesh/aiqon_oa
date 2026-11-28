# aiqon_oa
Predicts how long a cargo ship will wait before it reaches a berth at Savannah or Charleston, how sure the model is, and why.

## Feature:
- The chance of a long wait, meaning 50% or more above the port's normal
- Confidence: low, medium or high
- The expected wait with a likely range
- The top three reasons and one suggested action

## How it works
1. **Calls.** Each cargo ship visit is cut out of the raw AIS points. Entry is the first point inside the port box. Berth is the first time the ship sits still for an hour inside a berth zone.
2. **Berth zones.** AIS has no berth map, so zones are found from the data: grid cells where several ships sit still and more report moored than anchored.
3. **Delay and congestion.** Delay is entry-to-berth time minus the port's normal. Normal is the median of calls that had already finished in the last 30 days. Congestion is a delay of 50% or more above normal. There is no fixed threshold.
4. **Features at entry.** Only what is known when the ship enters: ships waiting, at berth and moving, berth fullness, arrivals in the last 6 and 24 hours, recent waits, ship size, local hour, and wind and waves from the nearest NOAA buoy.
5. **Models.** LightGBM for the congestion yes or no, calibrated with a small logistic fit, plus three delay models for the likely range. The alert cutoff treats a miss as 3 times worse than a false alarm.
6. **Reasons.** LightGBM's own per-prediction contributions pick the top three factors. Each one becomes a plain sentence, and the strongest risk factor picks the action.

Results and tables are in the PDF report.

## Quick start

```bash
uv sync && uv run pull && uv run weather && uv run prep && uv run train
```

`pull` downloads about six months of AIS and takes a couple of hours. It is safe to stop and run again.

```bash
uv run dev
```

```bash
cd web && pnpm i && pnpm dev
```

- Can See Output in: `http://localhost:5173`

## Folders
- `src/data`: AIS download, port boxes, day helper
- `src/calls`: visits, berth zones, labels
- `src/features`: features at entry
- `src/model`: training, prediction, explanations
- `src/api`: FastAPI with `/defaults` and `/predict`
- `web`: the React page

## Stack
- DuckDB: reads and joins the AIS files
- LightGBM: the models and the reasons
- scikit-learn: calibration and metrics
- FastAPI: the API
- React, Vite and Tailwind: the page

# Thanks.