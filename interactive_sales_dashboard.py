from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dcc, html


DATA_FILE = Path("cleaned_data_updated.csv")


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, keep_default_na=False)

    df["sales"] = pd.to_numeric(df["sales"], errors="coerce")
    df["quantityordered"] = pd.to_numeric(df["quantityordered"], errors="coerce")
    df["orderdate"] = pd.to_datetime(df["orderdate"], errors="coerce")

    df = df[df["sales"].notna()].copy()

    if "year_id" in df.columns:
        df["year"] = pd.to_numeric(df["year_id"], errors="coerce")
    else:
        df["year"] = df["orderdate"].dt.year

    if df["year"].isna().all():
        df["year"] = df["orderdate"].dt.year

    df["year"] = df["year"].fillna(0).astype(int)
    df["year_month"] = df["orderdate"].dt.to_period("M").astype(str)

    # Keep blank category labels out of filters/charts.
    for col in ["country", "customername", "city", "productline", "status", "dealsize"]:
        if col in df.columns:
            df[col] = df[col].replace("", "Unknown")

    return df


def create_app(df: pd.DataFrame) -> Dash:
    app = Dash(__name__)

    year_options = [{"label": str(y), "value": int(y)} for y in sorted(df["year"].dropna().unique()) if int(y) > 0]
    country_options = [{"label": c, "value": c} for c in sorted(df["country"].dropna().unique())]
    customer_options = [{"label": c, "value": c} for c in sorted(df["customername"].dropna().unique())]

    app.layout = html.Div(
        style={"fontFamily": "Segoe UI, Arial, sans-serif", "padding": "16px", "maxWidth": "1400px", "margin": "0 auto"},
        children=[
            html.H2("Interactive Sales Relationships Dashboard"),
            html.P("Filter by year, country, and company to explore sales relationships."),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "repeat(3, minmax(260px, 1fr))", "gap": "12px", "marginBottom": "12px"},
                children=[
                    html.Div(
                        children=[
                            html.Label("Year"),
                            dcc.Dropdown(id="year-filter", options=year_options, multi=True, placeholder="All years"),
                        ]
                    ),
                    html.Div(
                        children=[
                            html.Label("Country"),
                            dcc.Dropdown(id="country-filter", options=country_options, multi=True, placeholder="All countries"),
                        ]
                    ),
                    html.Div(
                        children=[
                            html.Label("Customer"),
                            dcc.Dropdown(id="customer-filter", options=customer_options, multi=True, placeholder="All customers"),
                        ]
                    ),
                ],
            ),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "repeat(3, minmax(180px, 1fr))", "gap": "10px", "marginBottom": "12px"},
                children=[
                    html.Div(id="kpi-total-sales", style={"padding": "10px", "background": "#f3f6fb", "borderRadius": "8px"}),
                    html.Div(id="kpi-total-orders", style={"padding": "10px", "background": "#f3f6fb", "borderRadius": "8px"}),
                    html.Div(id="kpi-total-quantity", style={"padding": "10px", "background": "#f3f6fb", "borderRadius": "8px"}),
                ],
            ),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"},
                children=[
                    dcc.Graph(id="monthly-sales-line"),
                    dcc.Graph(id="top-cities-bar"),
                    dcc.Graph(id="country-product-heatmap"),
                    dcc.Graph(id="status-dealsize-grouped"),
                ],
            ),
        ],
    )

    @app.callback(
        Output("kpi-total-sales", "children"),
        Output("kpi-total-orders", "children"),
        Output("kpi-total-quantity", "children"),
        Output("monthly-sales-line", "figure"),
        Output("top-cities-bar", "figure"),
        Output("country-product-heatmap", "figure"),
        Output("status-dealsize-grouped", "figure"),
        Input("year-filter", "value"),
        Input("country-filter", "value"),
        Input("customer-filter", "value"),
    )
    def update_dashboard(selected_years: list[int] | None, selected_countries: list[str] | None, selected_customers: list[str] | None):
        filtered = df.copy()

        if selected_years:
            filtered = filtered[filtered["year"].isin(selected_years)]
        if selected_countries:
            filtered = filtered[filtered["country"].isin(selected_countries)]
        if selected_customers:
            filtered = filtered[filtered["customername"].isin(selected_customers)]

        if filtered.empty:
            empty_fig = px.scatter(title="No data for selected filters")
            return "Total Sales: 0", "Total Orders: 0", "Total Quantity: 0", empty_fig, empty_fig, empty_fig, empty_fig

        total_sales = filtered["sales"].sum()
        total_orders = len(filtered)
        total_quantity = filtered["quantityordered"].sum()

        monthly = (
            filtered.groupby("year_month", dropna=False)["sales"]
            .sum()
            .reset_index(name="total_sales")
            .sort_values("year_month")
        )
        monthly_fig = px.line(monthly, x="year_month", y="total_sales", markers=True, title="Monthly Sales Trend")
        monthly_fig.update_layout(xaxis_title="Year-Month", yaxis_title="Total Sales")

        top_cities = (
            filtered.groupby("city", dropna=False)["sales"]
            .sum()
            .reset_index(name="total_sales")
            .sort_values("total_sales", ascending=False)
            .head(12)
            .sort_values("total_sales", ascending=True)
        )
        cities_fig = px.bar(top_cities, x="total_sales", y="city", orientation="h", title="Top 12 Cities by Sales")
        cities_fig.update_layout(xaxis_title="Total Sales", yaxis_title="City")

        country_product = (
            filtered.groupby(["country", "productline"], dropna=False)["sales"]
            .sum()
            .reset_index(name="total_sales")
        )
        heatmap_fig = px.density_heatmap(
            country_product,
            x="productline",
            y="country",
            z="total_sales",
            histfunc="sum",
            title="Country to Product Sales Heatmap",
            color_continuous_scale="YlGnBu",
        )

        status_dealsize = (
            filtered.groupby(["status", "dealsize"], dropna=False)["sales"]
            .sum()
            .reset_index(name="total_sales")
        )
        status_fig = px.bar(
            status_dealsize,
            x="status",
            y="total_sales",
            color="dealsize",
            barmode="group",
            title="Sales by Status and Deal Size",
        )

        return (
            f"Total Sales: {total_sales:,.2f}",
            f"Total Orders: {total_orders:,}",
            f"Total Quantity: {total_quantity:,.0f}",
            monthly_fig,
            cities_fig,
            heatmap_fig,
            status_fig,
        )

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Interactive Plotly Dash app for sales relationship analysis.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind the dashboard server")
    parser.add_argument("--port", type=int, default=8050, help="Port for the dashboard server")
    parser.add_argument("--check", action="store_true", help="Validate imports/data loading and exit")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = load_data()

    if args.check:
        print(f"Check successful. Loaded rows: {len(df)}")
        return

    app = create_app(df)
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
