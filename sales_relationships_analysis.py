import json
from pathlib import Path

import pandas as pd


INPUT_FILE = Path("cleaned_data_updated.csv")
OUTPUT_FILE = Path("cleaned_data_updated.csv")
FALLBACK_OUTPUT_FILE = Path("cleaned_data_updated_with_profit.csv")
REPORT_DIR = Path("analysis_outputs")


def _safe_mode(series: pd.Series) -> object:
    mode_values = series.mode(dropna=True)
    return mode_values.iloc[0] if not mode_values.empty else pd.NA


def _json_safe(value: object) -> object:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return str(value)
    return value


def summarize_extremes(df: pd.DataFrame, value_col: str, group_col: str) -> dict:
    totals = df.groupby(group_col, dropna=False)[value_col].sum().reset_index(name="total")
    totals = totals.sort_values("total", ascending=False).reset_index(drop=True)

    if totals.empty:
        return {
            "max": None,
            "min": None,
        }

    return {
        "max": {
            group_col: _json_safe(totals.loc[0, group_col]),
            "total": float(totals.loc[0, "total"]),
        },
        "min": {
            group_col: _json_safe(totals.loc[len(totals) - 1, group_col]),
            "total": float(totals.loc[len(totals) - 1, "total"]),
        },
    }


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT_FILE, keep_default_na=False)

    # Ensure expected numeric columns are treated numerically.
    df["quantityordered"] = pd.to_numeric(df["quantityordered"], errors="coerce")
    df["priceeach"] = pd.to_numeric(df["priceeach"], errors="coerce")
    df["sales"] = pd.to_numeric(df["sales"], errors="coerce")

    # Requested derived columns.
    df["total_price"] = df["quantityordered"] * df["priceeach"]
    df["profit"] = df["total_price"] - df["sales"]

    # Keep date helpers for monthly/yearly analysis.
    df["orderdate"] = pd.to_datetime(df["orderdate"], errors="coerce")
    df = df[df["orderdate"].notna()].copy()
    df["year"] = df["orderdate"].dt.year
    df["month"] = df["orderdate"].dt.month
    df["year_month"] = df["orderdate"].dt.to_period("M").astype(str)

    # Update main CSV with derived columns.
    df_to_save = df.drop(columns=["year", "month", "year_month"])
    output_written = OUTPUT_FILE
    try:
        df_to_save.to_csv(OUTPUT_FILE, index=False)
    except PermissionError:
        output_written = FALLBACK_OUTPUT_FILE
        df_to_save.to_csv(FALLBACK_OUTPUT_FILE, index=False)

    # 1) Monthly sales.
    monthly_sales = (
        df.groupby(["year", "month", "year_month"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values(["year", "month"])
    )
    monthly_sales.to_csv(REPORT_DIR / "monthly_sales.csv", index=False)

    # 2) City sales and highest city.
    city_sales = (
        df.groupby("city", dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values("total_sales", ascending=False)
    )
    city_sales.to_csv(REPORT_DIR / "city_sales.csv", index=False)

    # 3) Company sales + deal size/status profile.
    company_summary = (
        df.groupby("customername", dropna=False)
        .agg(
            total_sales=("sales", "sum"),
            total_orders=("customername", "size"),
            primary_dealsize=("dealsize", _safe_mode),
            primary_status=("status", _safe_mode),
        )
        .reset_index()
        .sort_values("total_sales", ascending=False)
    )
    company_summary.to_csv(REPORT_DIR / "company_sales_status_dealsize.csv", index=False)

    # 4) Company to product and sales.
    company_product_sales = (
        df.groupby(["customername", "productline"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values("total_sales", ascending=False)
    )
    company_product_sales.to_csv(REPORT_DIR / "company_to_product_sales.csv", index=False)

    # 5) Country to product sales.
    country_product_sales = (
        df.groupby(["country", "productline"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values("total_sales", ascending=False)
    )
    country_product_sales.to_csv(REPORT_DIR / "country_to_product_sales.csv", index=False)

    # 6) Country to quantity.
    country_quantity = (
        df.groupby("country", dropna=False)["quantityordered"]
        .sum()
        .reset_index(name="total_quantity")
        .sort_values("total_quantity", ascending=False)
    )
    country_quantity.to_csv(REPORT_DIR / "country_to_quantity.csv", index=False)

    # 7) Customer monthly sales.
    customer_monthly_sales = (
        df.groupby(["customername", "year_month"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values(["customername", "year_month"])
    )
    customer_monthly_sales.to_csv(REPORT_DIR / "customer_monthly_sales.csv", index=False)

    # 8) Monthly order counts.
    monthly_orders = (
        df.groupby("year_month", dropna=False)
        .size()
        .reset_index(name="total_orders")
        .sort_values("year_month")
    )
    monthly_orders.to_csv(REPORT_DIR / "monthly_orders.csv", index=False)

    # 9) Yearwise sales.
    yearly_sales = (
        df.groupby("year", dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values("year")
    )
    yearly_sales.to_csv(REPORT_DIR / "yearly_sales.csv", index=False)

    # 10) Yearwise product sales.
    yearwise_product_sales = (
        df.groupby(["year", "productline"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values(["year", "total_sales"], ascending=[True, False])
    )
    yearwise_product_sales.to_csv(REPORT_DIR / "yearwise_product_sales.csv", index=False)

    # 11) Product-wise top country by sales.
    product_country_sales = (
        df.groupby(["productline", "country"], dropna=False)["sales"]
        .sum()
        .reset_index(name="total_sales")
        .sort_values(["productline", "total_sales"], ascending=[True, False])
    )
    top_country_per_product = (
        product_country_sales.groupby("productline", as_index=False)
        .first()
        .rename(columns={"country": "top_country"})
    )
    top_country_per_product.to_csv(REPORT_DIR / "product_top_country_sales.csv", index=False)

    # 12) Overall totals.
    overall = {
        "total_sales_sum": float(df["sales"].sum()),
        "total_price_sum": float(df["total_price"].sum()),
        "total_profit_sum": float(df["profit"].sum()),
    }

    # Requested max/min relation highlights.
    relation_extremes = {
        "city_sales": summarize_extremes(df, "sales", "city"),
        "company_sales": summarize_extremes(df, "sales", "customername"),
        "country_sales": summarize_extremes(df, "sales", "country"),
        "product_sales": summarize_extremes(df, "sales", "productline"),
        "monthly_sales": summarize_extremes(df, "sales", "year_month"),
        "yearly_sales": summarize_extremes(df, "sales", "year"),
        "country_quantity": summarize_extremes(df, "quantityordered", "country"),
    }

    summary_report = {
        "overall_totals": overall,
        "output_csv": str(output_written),
        "relation_extremes": relation_extremes,
        "generated_files": [
            "monthly_sales.csv",
            "city_sales.csv",
            "company_sales_status_dealsize.csv",
            "company_to_product_sales.csv",
            "country_to_product_sales.csv",
            "country_to_quantity.csv",
            "customer_monthly_sales.csv",
            "monthly_orders.csv",
            "yearly_sales.csv",
            "yearwise_product_sales.csv",
            "product_top_country_sales.csv",
        ],
    }

    with (REPORT_DIR / "summary_report.json").open("w", encoding="utf-8") as fp:
        json.dump(summary_report, fp, indent=2)

    print("Updated CSV with new columns: total_price, profit")
    print(f"Output file: {output_written.resolve()}")
    print(f"Total sales sum: {overall['total_sales_sum']:.2f}")
    print(f"Total price sum: {overall['total_price_sum']:.2f}")
    print(f"Total profit sum: {overall['total_profit_sum']:.2f}")
    print(f"Reports saved in: {REPORT_DIR.resolve()}")


if __name__ == "__main__":
    main()
