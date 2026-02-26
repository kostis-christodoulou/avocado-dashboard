# Avocado Sales Explorer

An interactive Dash dashboard for exploring US Hass Avocado Board weekly sales data (2015–2023).

---

## What It Does

The dashboard lets you slice the avocado dataset by **date range**, **avocado type** (conventional / organic), and **region**, then explore the data across five tabs:

| Tab | What you see |
|---|---|
| **Overview** | Four KPI cards + monthly average price line chart |
| **Seasonality** | Price seasonality by month, average volume by month, year × month price heatmap |
| **Regional** | Top & bottom N regions by average price, revenue, or volume |
| **Volume vs Price** | Scatter plot with OLS trend lines; confirms the Law of Demand |
| **Product Mix** | PLU size breakdown (4046 / 4225 / 4770) and bag size preferences |

All charts react instantly to the global controls at the top.

---

## Project Structure

```
avocado/
├── app.py               # Main Dash application (entry point)
├── avocado.csv          # Dataset (~52,000 weekly observations, 59 regions)
├── requirements.txt     # Python dependencies
├── render.yaml          # Render.com deployment config
├── dashboardplan.md     # Original design plan
└── prompt-used.md       # Prompt used to generate the app
```

---

## Local Setup

### Prerequisites

- Python 3.9 or later
- `pip`

### Steps

```bash
# 1. Navigate to the project folder
cd avocado/

# 2. (Optional but recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
```

Then open your browser at **http://127.0.0.1:8050**

The app runs in debug mode locally, so any code change will hot-reload the page automatically.

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `dash` | ≥ 2.14 | Web app framework |
| `dash-bootstrap-components` | ≥ 1.5 | Responsive layout (tabs, cards, grid) |
| `plotly` | ≥ 5.18 | Interactive charts |
| `pandas` | ≥ 2.0 | Data loading and transformation |
| `numpy` | ≥ 1.24 | Numerical operations |
| `statsmodels` | ≥ 0.14 | OLS trend lines in scatter plot |
| `gunicorn` | ≥ 21.0 | Production WSGI server (Render.com) |

---

## Dataset

**Source:** [Hass Avocado Board via Kaggle](https://www.kaggle.com/datasets/timmate/avocado-prices-2020)

**File:** `avocado.csv` — must be placed in the same folder as `app.py`.

Key columns:

| Column | Description |
|---|---|
| `date` | Week ending date |
| `average_price` | Average retail price per avocado ($) |
| `total_volume` | Total units sold that week |
| `plu4046` | Volume of small Hass avocados (PLU 4046) |
| `plu4225` | Volume of large Hass avocados (PLU 4225) |
| `plu4770` | Volume of extra-large Hass avocados (PLU 4770) |
| `small_bags` | Units sold in small bags |
| `large_bags` | Units sold in large bags |
| `xlarge_bags` | Units sold in XL bags |
| `type` | `conventional` or `organic` |
| `region` | US metro area or region name |

The app automatically handles column name variations across different Kaggle CSV versions (e.g. the `smal_bags` typo in the 2015–2023 dataset, and `geography` vs `region`).

---

## Deploying to Render.com

The `render.yaml` file is already configured:

```yaml
services:
  - type: web
    name: avocado-dashboard
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn app:server --bind 0.0.0.0:$PORT
    envVars:
      - key: PYTHON_VERSION
        value: "3.11.0"
```

**Steps:**

1. Push this folder to a GitHub repository.
2. Go to [render.com](https://render.com) → **New → Web Service**.
3. Connect your GitHub repo and select the `avocado/` folder as the root directory (or set it as the repo root).
4. Render will detect `render.yaml` and configure everything automatically.
5. Click **Deploy**. Your dashboard will be live at `https://<your-service-name>.onrender.com`.

> **Note:** On Render's free tier the service spins down after inactivity. The first request after a sleep period may take ~30 seconds to wake up.

---

## Architecture Notes

- **Data is loaded once at startup** into a global `DF` DataFrame — no repeated disk reads on each user interaction.
- **`filter_df()`** is the single filtering function called by every callback, keeping logic DRY.
- **`server = app.server`** exposes the underlying Flask object so Gunicorn can find the WSGI entry point.
- Aggregate regions (`TotalUS`, `Total US`) are excluded automatically on load.
