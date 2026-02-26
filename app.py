# ─────────────────────────────────────────────────────────────────────────────
# Avocado Sales Explorer — interactive Dash dashboard
#
# SETUP: place avocado.csv in the same folder as this file, then run:
#   pip install -r requirements.txt
#   python app.py
#
# For Render.com: gunicorn app:server  (see render.yaml)
# ─────────────────────────────────────────────────────────────────────────────

import re

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from dash import Input, Output, dcc, html

# ── Global chart style ────────────────────────────────────────────────────────
_tpl = go.layout.Template()
_tpl.layout.paper_bgcolor = "#FAFAFA"
_tpl.layout.plot_bgcolor = "#FAFAFA"
pio.templates["_app"] = _tpl
pio.templates.default = "plotly+_app"

# ─────────────────────────── Data loading ────────────────────────────────────

DATA_PATH = "avocado.csv"

MONTH_ORDER = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _clean_col(name: str) -> str:
    """Replicate janitor clean_names(): lowercase, non-alphanumeric → underscore."""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df.columns = [_clean_col(c) for c in df.columns]

    # Handle alternative column names from different Kaggle CSV versions
    renames = {}
    if "geography" in df.columns and "region" not in df.columns:
        renames["geography"] = "region"
    if "smal_bags" in df.columns:          # typo present in the 2015-2023 dataset
        renames["smal_bags"] = "small_bags"
    for raw, clean in [("4046", "plu4046"), ("4225", "plu4225"), ("4770", "plu4770")]:
        if raw in df.columns and clean not in df.columns:
            renames[raw] = clean
    if renames:
        df = df.rename(columns=renames)

    df["date"] = pd.to_datetime(df["date"], dayfirst=True)
    df = df[~df["region"].str.lower().isin(["totalus", "total us"])].copy()

    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.month_name()
    df["revenue"] = df["average_price"] * df["total_volume"]

    # 2023 data after October is unreliable — exclude it
    df = df[~((df["year"] == 2023) & (df["month"] > 10))]

    return df.sort_values(["date", "region", "type"]).reset_index(drop=True)


DF = load_data()

YEARS = sorted(DF["year"].unique().tolist())
MIN_YEAR, MAX_YEAR = int(YEARS[0]), int(YEARS[-1])
REGIONS = sorted(DF["region"].unique().tolist())
TYPES = sorted(DF["type"].unique().tolist())   # e.g. ['conventional', 'organic']

# Consistent colour per type across all charts
_PALETTE = px.colors.qualitative.Set2
TYPE_COLORS = {t: _PALETTE[i] for i, t in enumerate(TYPES)}

# ─────────────────────────── Helpers ─────────────────────────────────────────


def filter_df(year_range, types, regions) -> pd.DataFrame:
    y0, y1 = year_range
    mask = (DF["year"] >= y0) & (DF["year"] <= y1)
    if types:
        mask &= DF["type"].isin(types)
    if regions:
        mask &= DF["region"].isin(regions)
    return DF[mask].copy()


def kpi_card(title: str, value: str) -> dbc.Col:
    return dbc.Col(
        dbc.Card(
            dbc.CardBody([
                html.P(title, className="text-muted mb-0 small"),
                html.H4(value, className="mb-0 fw-bold"),
            ]),
            className="shadow-sm text-center h-100",
        ),
        xs=6, md=3, className="mb-3",
    )


# ─────────────────────────── Layout ──────────────────────────────────────────

global_controls = dbc.Card(
    dbc.CardBody([
        dbc.Row([
            # ── Date slider ──────────────────────────────────────────────────
            dbc.Col([
                html.Label("Year range", className="fw-semibold small"),
                dcc.RangeSlider(
                    id="year-slider",
                    min=MIN_YEAR, max=MAX_YEAR, step=1,
                    value=[MIN_YEAR, MAX_YEAR],
                    marks={
                        y: {"label": str(y), "style": {"fontSize": "11px"}}
                        for y in YEARS
                    },
                    tooltip={"placement": "bottom", "always_visible": False},
                    allowCross=False,
                ),
            ], md=6),

            # ── Type checklist ───────────────────────────────────────────────
            dbc.Col([
                html.Label("Type", className="fw-semibold small"),
                dcc.Checklist(
                    id="type-filter",
                    options=[
                        {"label": f"  {t.capitalize()}", "value": t}
                        for t in TYPES
                    ],
                    value=list(TYPES),
                    inline=True,
                    inputStyle={"marginRight": "4px"},
                    labelStyle={"marginRight": "18px", "fontSize": "14px"},
                ),
            ], md=2, className="d-flex flex-column justify-content-center"),

            # ── Region dropdown ──────────────────────────────────────────────
            dbc.Col([
                html.Label("Region(s)", className="fw-semibold small"),
                dcc.Dropdown(
                    id="region-filter",
                    options=[{"label": r, "value": r} for r in REGIONS],
                    value=[],
                    multi=True,
                    placeholder="All regions",
                    clearable=True,
                ),
            ], md=4),
        ], className="g-3 align-items-end"),
    ]),
    className="mb-3",
)

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
server = app.server   # Gunicorn entry point for Render.com

app.layout = dbc.Container([
    dbc.Row(dbc.Col(html.H3("Avocado Sales Explorer", className="my-3 fw-bold"))),
    global_controls,
    dbc.Tabs([

        # ── Tab 1: Overview ───────────────────────────────────────────────────
        dbc.Tab(label="Overview", children=[
            html.Br(),
            dbc.Row(id="overview-kpis"),
            dcc.Graph(id="overview-trend"),
            dcc.Graph(id="overview-volume"),
        ]),

        # ── Tab 2: Seasonality ────────────────────────────────────────────────
        dbc.Tab(label="Seasonality", children=[
            html.Br(),
            dbc.Row([
                dbc.Col(dcc.Graph(id="season-price"), md=6),
                dbc.Col(dcc.Graph(id="season-vol"), md=6),
            ]),
            dcc.Graph(id="season-heatmap"),
        ]),

        # ── Tab 3: Regional ───────────────────────────────────────────────────
        dbc.Tab(label="Regional", children=[
            html.Br(),
            dbc.Row([
                dbc.Col([
                    html.Label("Metric", className="fw-semibold small"),
                    dcc.RadioItems(
                        id="regional-metric",
                        options=[
                            {"label": "  Average Price", "value": "average_price"},
                            {"label": "  Total Revenue", "value": "revenue"},
                            {"label": "  Total Volume", "value": "total_volume"},
                        ],
                        value="average_price",
                        inline=True,
                        inputStyle={"marginRight": "4px"},
                        labelStyle={"marginRight": "16px", "fontSize": "14px"},
                    ),
                ], md=7),
                dbc.Col([
                    html.Label("Top N regions", className="fw-semibold small"),
                    dcc.Slider(
                        id="top-n-slider",
                        min=5, max=20, step=1, value=10,
                        marks={i: str(i) for i in range(5, 21, 5)},
                        tooltip={"placement": "bottom", "always_visible": False},
                    ),
                ], md=5),
            ], className="mb-3 g-3 align-items-center"),
            dbc.Row([
                dbc.Col(dcc.Graph(id="regional-top-conventional"), md=6),
                dbc.Col(dcc.Graph(id="regional-top-organic"), md=6),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(id="regional-bot-conventional"), md=6),
                dbc.Col(dcc.Graph(id="regional-bot-organic"), md=6),
            ]),
        ]),

        # ── Tab 4: Volume vs Price ────────────────────────────────────────────
        dbc.Tab(label="Volume vs Price", children=[
            html.Br(),
            html.Div(id="scatter-note"),
            dbc.Row([
                dbc.Col(dcc.Graph(id="scatter-chart-0"), md=6),
                dbc.Col(dcc.Graph(id="scatter-chart-1"), md=6),
            ]),
        ]),

        # ── Tab 5: Product Mix ────────────────────────────────────────────────
        dbc.Tab(label="Product Mix", children=[
            html.Br(),
            dbc.Row([
                dbc.Col(dcc.Graph(id="mix-plu"), md=6),
                dbc.Col(dcc.Graph(id="mix-bags"), md=6),
            ]),
        ]),

    ], className="mb-4"),
], fluid=True)

# ─────────────────────────── Callbacks ───────────────────────────────────────

# ── Tab 1: Overview ───────────────────────────────────────────────────────────

@app.callback(
    Output("overview-kpis", "children"),
    Output("overview-trend", "figure"),
    Output("overview-volume", "figure"),
    Input("year-slider", "value"),
    Input("type-filter", "value"),
    Input("region-filter", "value"),
)
def update_overview(year_range, types, regions):
    dff = filter_df(year_range, types, regions)
    empty = px.scatter(title="No data for the selected filters")

    if dff.empty:
        return [], empty, empty

    kpis = [
        kpi_card("Avg Price", f"${dff['average_price'].mean():.2f}"),
        kpi_card("Total Volume", f"{dff['total_volume'].sum() / 1e6:.1f}M lbs"),
        kpi_card("Est. Revenue", f"${dff['revenue'].sum() / 1e9:.2f}B"),
        kpi_card("Weeks in range", f"{dff['date'].nunique():,}"),
    ]

    monthly = (
        dff
        .assign(month_start=dff["date"].dt.to_period("M").dt.to_timestamp())
        .groupby(["month_start", "type"], as_index=False)
        .agg(average_price=("average_price", "mean"), total_volume=("total_volume", "sum"))
    )

    fig_price = px.line(
        monthly,
        x="month_start", y="average_price", color="type",
        color_discrete_map=TYPE_COLORS,
        labels={"average_price": "Avg Price ($)", "month_start": "", "type": "Type"},
        title="Monthly Average Price by Type",
    )
    fig_price.update_layout(hovermode="x unified")

    fig_volume = px.line(
        monthly,
        x="month_start", y="total_volume",
        facet_col="type",
        color="type",
        color_discrete_map=TYPE_COLORS,
        labels={"total_volume": "Total Volume (lbs)", "month_start": "", "type": "Type"},
        title="Monthly Total Volume by Type",
    )
    fig_volume.update_yaxes(matches=None, showticklabels=True)
    fig_volume.update_layout(hovermode="x unified", showlegend=False)

    return kpis, fig_price, fig_volume


# ── Tab 2: Seasonality ────────────────────────────────────────────────────────

@app.callback(
    Output("season-price", "figure"),
    Output("season-vol", "figure"),
    Output("season-heatmap", "figure"),
    Input("year-slider", "value"),
    Input("type-filter", "value"),
    Input("region-filter", "value"),
)
def update_seasonality(year_range, types, regions):
    dff = filter_df(year_range, types, regions)
    empty = px.scatter(title="No data for the selected filters")

    if dff.empty:
        return empty, empty, empty

    # Seasonal price line
    mp = (
        dff
        .groupby(["month_name", "type"], as_index=False)["average_price"].mean()
        .assign(mn=lambda x: pd.to_datetime(x["month_name"], format="%B").dt.month)
        .sort_values("mn")
    )
    fig1 = px.line(
        mp, x="month_name", y="average_price", color="type", markers=True,
        color_discrete_map=TYPE_COLORS,
        category_orders={"month_name": MONTH_ORDER},
        labels={"average_price": "Avg Price ($)", "month_name": "Month", "type": "Type"},
        title="Price Seasonality",
    )

    # Monthly volume bar
    mv = (
        dff
        .groupby("month_name", as_index=False)["total_volume"].mean()
        .assign(mn=lambda x: pd.to_datetime(x["month_name"], format="%B").dt.month)
        .sort_values("mn")
    )
    fig2 = px.bar(
        mv, x="month_name", y="total_volume",
        category_orders={"month_name": MONTH_ORDER},
        color_discrete_sequence=["#FF9800"],
        labels={"total_volume": "Avg Volume (lbs)", "month_name": "Month"},
        title="Average Volume by Month",
    )

    # Year × month heatmap
    hm = (
        dff
        .groupby(["year", "month"])["average_price"]
        .mean()
        .reset_index()
        .pivot(index="year", columns="month", values="average_price")
    )
    hm.columns = [MONTH_ORDER[m - 1][:3] for m in hm.columns]
    fig3 = px.imshow(
        hm,
        color_continuous_scale="RdYlGn_r",
        aspect="auto",
        labels={"color": "Avg Price ($)"},
        title="Price Heatmap: Year × Month",
    )
    fig3.update_xaxes(side="bottom")

    return fig1, fig2, fig3


# ── Tab 3: Regional ───────────────────────────────────────────────────────────

@app.callback(
    Output("regional-top-conventional", "figure"),
    Output("regional-top-organic", "figure"),
    Output("regional-bot-conventional", "figure"),
    Output("regional-bot-organic", "figure"),
    Input("year-slider", "value"),
    Input("type-filter", "value"),
    Input("region-filter", "value"),
    Input("regional-metric", "value"),
    Input("top-n-slider", "value"),
)
def update_regional(year_range, types, regions, metric, top_n):
    dff = filter_df(year_range, types, regions)
    empty = px.scatter(title="No data for the selected filters")

    if dff.empty:
        return empty, empty, empty, empty

    agg_fn = "mean" if metric == "average_price" else "sum"
    label_map = {
        "average_price": "Avg Price ($)",
        "revenue": "Total Revenue ($)",
        "total_volume": "Total Volume (lbs)",
    }
    chart_h = max(320, top_n * 38)

    def make_tier_fig(t, tier):
        subset = dff[dff["type"] == t]
        if subset.empty:
            return px.scatter(title=f"No data — {t.capitalize()}")

        regional = (
            subset.groupby("region")[metric]
            .agg(agg_fn)
            .reset_index()
            .sort_values(metric, ascending=False)
        )
        if tier == "Top":
            data = regional.head(top_n).sort_values(metric)
            color = "#E53935"
        else:
            data = regional.tail(top_n).sort_values(metric, ascending=False).sort_values(metric)
            color = "#1E88E5"

        fig = px.bar(
            data,
            y="region", x=metric,
            orientation="h",
            labels={metric: label_map[metric], "region": ""},
            title=f"{t.capitalize()} — {tier} {top_n} Regions",
        )
        fig.update_traces(marker_color=color)
        fig.update_layout(height=chart_h, showlegend=False)
        return fig

    return (
        make_tier_fig("conventional", "Top"),
        make_tier_fig("organic", "Top"),
        make_tier_fig("conventional", "Bottom"),
        make_tier_fig("organic", "Bottom"),
    )


# ── Tab 4: Volume vs Price ─────────────────────────────────────────────────────

@app.callback(
    Output("scatter-note", "children"),
    Output("scatter-chart-0", "figure"),
    Output("scatter-chart-1", "figure"),
    Input("year-slider", "value"),
    Input("type-filter", "value"),
    Input("region-filter", "value"),
)
def update_scatter(year_range, types, regions):
    dff = filter_df(year_range, types, regions)
    empty = px.scatter()

    if dff.empty:
        return dbc.Alert("No data for the selected filters.", color="warning"), empty, empty

    # Build one figure per type (in sorted order so indices are stable)
    active_types = sorted(t for t in TYPES if t in (types or TYPES) and t in dff["type"].unique())

    figs = []
    corr_parts = []
    for t in active_types:
        subset = dff[dff["type"] == t]
        corr = subset["average_price"].corr(subset["total_volume"])
        corr_parts.append(f"{t.capitalize()}: {corr:.3f}")

        sample = subset.sample(min(2000, len(subset)), random_state=42)
        fig = px.scatter(
            sample,
            x="total_volume", y="average_price",
            opacity=0.35,
            color_discrete_sequence=[TYPE_COLORS[t]],
            trendline="ols",
            hover_data={"date": "|%B %d, %Y"},
            labels={
                "total_volume": "Total Volume (lbs)",
                "average_price": "Avg Price ($)",
                "date": "Date",
            },
            title=f"{t.capitalize()} — Volume vs Price",
        )
        fig.update_layout(hovermode="closest", showlegend=False)
        figs.append(fig)

    # Pad to always return two outputs
    while len(figs) < 2:
        figs.append(empty)

    note = dbc.Alert(
        "Pearson correlation (price vs volume) — " + "  |  ".join(corr_parts) +
        "  —  Negative values confirm the Law of Demand.",
        color="info", className="mb-2",
    )

    return note, figs[0], figs[1]


# ── Tab 5: Product Mix ────────────────────────────────────────────────────────

@app.callback(
    Output("mix-plu", "figure"),
    Output("mix-bags", "figure"),
    Input("year-slider", "value"),
    Input("type-filter", "value"),
    Input("region-filter", "value"),
)
def update_mix(year_range, types, regions):
    dff = filter_df(year_range, types, regions)
    empty = px.scatter(title="No data for the selected filters")

    if dff.empty:
        return empty, empty

    # PLU breakdown — stacked bar, one per type (faceted), with % labels
    plu_map = {
        "plu4046": "Small (4046)",
        "plu4225": "Large (4225)",
        "plu4770": "XLarge (4770)",
    }
    avail_plu = [c for c in plu_map if c in dff.columns]
    plu_data = (
        dff[avail_plu + ["type"]]
        .melt(id_vars="type", var_name="PLU", value_name="Volume")
        .assign(PLU=lambda x: x["PLU"].map(plu_map))
        .groupby(["type", "PLU"], as_index=False)["Volume"].sum()
    )
    # % of total within each type
    plu_data["pct"] = (
        plu_data["Volume"]
        / plu_data.groupby("type")["Volume"].transform("sum")
        * 100
    )
    plu_data["label"] = plu_data["pct"].map("{:.1f}%".format)
    plu_data["mix"] = "PLU Mix"   # dummy x so each facet is a single stacked bar

    fig1 = px.bar(
        plu_data,
        x="mix", y="Volume", color="PLU",
        facet_col="type",
        barmode="stack",
        text="label",
        category_orders={"PLU": ["Small (4046)", "Large (4225)", "XLarge (4770)"]},
        labels={"Volume": "Total Volume (lbs)", "mix": "", "type": "Type"},
        title="PLU Size Breakdown by Type",
    )
    fig1.update_yaxes(matches=None, showticklabels=True)
    fig1.update_traces(textposition="inside", textfont_size=12)

    # Bag sizes — grouped bars per bag size, faceted by type
    bag_map = {
        "small_bags": "Small",
        "large_bags": "Large",
        "xlarge_bags": "XLarge",
    }
    avail_bags = [c for c in bag_map if c in dff.columns]
    bag_data = (
        dff[avail_bags + ["type"]]
        .melt(id_vars="type", var_name="Bag", value_name="Volume")
        .assign(Bag=lambda x: x["Bag"].map(bag_map))
        .groupby(["type", "Bag"], as_index=False)["Volume"].sum()
    )
    bag_data["pct"] = (
        bag_data["Volume"]
        / bag_data.groupby("type")["Volume"].transform("sum")
        * 100
    )
    bag_data["label"] = bag_data["pct"].map("{:.1f}%".format)
    bag_data["mix"] = "Bag Mix"

    fig2 = px.bar(
        bag_data,
        x="mix", y="Volume", color="Bag",
        facet_col="type",
        barmode="stack",
        text="label",
        category_orders={"Bag": ["Small", "Large", "XLarge"]},
        labels={"Volume": "Total Volume (lbs)", "mix": "", "type": "Type"},
        title="Bag Size Preferences by Type",
    )
    fig2.update_yaxes(matches=None, showticklabels=True)
    fig2.update_traces(textposition="inside", textfont_size=12)

    return fig1, fig2


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)
