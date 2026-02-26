# Avocado Dashboard Plan

## Overview

An interactive Dash application that lets GreenGrocer analysts explore the Hass Avocado Board dataset (2015–2023) through the same lenses as the assignment notebook, but with live controls.

---

## Data

- **Source:** `../data/avocado.csv` (same path the notebook uses)
- **Rows:** ~52,000 weekly observations across 59 regions
- **Key columns:** `date`, `average_price`, `total_volume`, `plu4046`, `plu4225`, `plu4770`, `smal_bags`, `large_bags`, `xlarge_bags`, `type`, `region`

---

## Global Controls (sidebar or top bar, always visible)

| Control | Type | Default |
|---|---|---|
| Date range | RangeSlider (weekly) | Full range: Jan 2015 – Dec 2023 |
| Avocado type | Checklist | Both (conventional + organic) |
| Region(s) | Dropdown (multi-select) | All regions |

All charts react to these three controls simultaneously.

---

## Layout: 5 Tabs

### Tab 1 — Overview
Four KPI cards showing totals/averages for the selected slice:
- Average price
- Total volume sold
- Estimated revenue (price × volume)
- Number of weeks in range

Below the cards: a **monthly line chart** of average price (one line per type), mirroring Q4 of the notebook.

### Tab 2 — Seasonality
- **Monthly price heatmap**: rows = year, columns = month, colour = average price. Reveals both trend and seasonality at a glance.
- **Monthly volume bar chart**: average volume by month (matching Q5 / Q10 of the notebook). Highlights Super Bowl (Feb) and summer dips.
- A toggle to switch the bar chart between price and volume.

### Tab 3 — Regional Analysis
- **Horizontal bar chart**: top N regions by average price or revenue (user picks N with a slider, 5–20).
- A **radio button** to switch metric: Average Price / Total Revenue.
- A **radio button** to compare: All types / Conventional only / Organic only.

This replicates Q6 and Q9 of the notebook interactively.

### Tab 4 — Volume vs Price
- **Scatter plot**: each point = one weekly observation; x = total volume (millions), y = average price; colour = type.
- Trend line overlaid per type (simple OLS, matching the `lmplot` in Q7).
- A slider to thin the data (random sample %) for performance on large selections.

### Tab 5 — Product Mix
- **Stacked bar chart**: PLU4046 / PLU4225 / PLU4770 / Bags as share of total volume.
- **Grouped bar chart**: Small / Large / XLarge bags by type (matching Q8).
- Both charts respond to the global date and region filters.

---

## File Structure

```
avocado/
├── app.py               # Main Dash app (entry point)
├── requirements.txt     # Python dependencies
├── render.yaml          # Render.com deployment config
└── assets/
    └── style.css        # Optional custom CSS (dark/light theme)
```

The data file stays at `../data/avocado.csv` (unchanged from the notebook).

---

## Tech Stack

| Package | Purpose |
|---|---|
| `dash` | App framework |
| `dash-bootstrap-components` | Layout (tabs, cards, grid) |
| `plotly` | All charts (replaces seaborn for interactivity) |
| `pandas` | Data loading and transformations |
| `gunicorn` | WSGI server for Render.com |

---

## Render.com Deployment

`render.yaml`:
```yaml
services:
  - type: web
    name: avocado-dashboard
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn app:server
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.0
```

`requirements.txt` will pin the four packages above plus gunicorn.

The `app.py` file must expose `server = app.server` for gunicorn to find the Flask entry point.

The data CSV will be read with a path relative to `app.py` at startup and cached in memory (no repeated disk reads on each callback).

---

## What I will NOT build (keeping scope tight)

- No authentication / login
- No database — CSV only
- No predictive modelling (out of scope for an exploration dashboard)
- No map choropleth (region names don't map cleanly to geo coordinates without extra work)

---

## Questions before I build

1. Should the data file be copied into the `avocado/` folder (so the app is self-contained), or keep the `../data/avocado.csv` relative path?
2. Do you have a preferred colour theme (light/dark, any brand colours)?
3. Any regions you want excluded by default (e.g., broad aggregates like "West" vs city-level)?
