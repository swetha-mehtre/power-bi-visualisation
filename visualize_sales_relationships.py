from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


REPORT_DIR = Path("analysis_outputs")
GRAPH_DIR = REPORT_DIR / "graphs"


def _prepare_graph_dir() -> None:
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)


def _save_current_plot(filename: str) -> None:
    output_path = GRAPH_DIR / filename
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()


def plot_city_sales() -> None:
    df = pd.read_csv(REPORT_DIR / "city_sales.csv")
    top = df.head(12).sort_values("total_sales", ascending=True)

    plt.figure(figsize=(11, 7))
    plt.barh(top["city"], top["total_sales"], color="#1f77b4")
    plt.title("Top 12 Cities by Total Sales")
    plt.xlabel("Total Sales")
    plt.ylabel("City")
    _save_current_plot("city_sales_top12_bar.png")


def plot_monthly_sales_trend() -> None:
    df = pd.read_csv(REPORT_DIR / "monthly_sales.csv")
    df["year_month"] = pd.to_datetime(df["year_month"], format="%Y-%m", errors="coerce")
    df = df.dropna(subset=["year_month"]).sort_values("year_month")

    plt.figure(figsize=(12, 6))
    plt.plot(df["year_month"], df["total_sales"], marker="o", linewidth=2, color="#d62728")
    plt.title("Monthly Sales Trend")
    plt.xlabel("Month")
    plt.ylabel("Total Sales")
    plt.xticks(rotation=45)
    plt.grid(axis="y", linestyle="--", alpha=0.4)
    _save_current_plot("monthly_sales_trend_line.png")


def plot_yearly_sales() -> None:
    df = pd.read_csv(REPORT_DIR / "yearly_sales.csv")

    plt.figure(figsize=(8, 5))
    plt.bar(df["year"].astype(str), df["total_sales"], color="#2ca02c")
    plt.title("Yearly Total Sales")
    plt.xlabel("Year")
    plt.ylabel("Total Sales")
    _save_current_plot("yearly_sales_bar.png")


def plot_country_quantity() -> None:
    df = pd.read_csv(REPORT_DIR / "country_to_quantity.csv")
    top = df.head(12).sort_values("total_quantity", ascending=True)

    plt.figure(figsize=(11, 7))
    plt.barh(top["country"], top["total_quantity"], color="#9467bd")
    plt.title("Top 12 Countries by Quantity Ordered")
    plt.xlabel("Total Quantity")
    plt.ylabel("Country")
    _save_current_plot("country_quantity_top12_barh.png")


def _plot_relation_heatmap(csv_name: str, row_col: str, col_col: str, value_col: str, title: str, output_file: str, top_rows: int = 12) -> None:
    df = pd.read_csv(REPORT_DIR / csv_name)
    row_totals = df.groupby(row_col, dropna=False)[value_col].sum().sort_values(ascending=False)
    top_entities = row_totals.head(top_rows).index
    filtered = df[df[row_col].isin(top_entities)]

    pivot = filtered.pivot_table(index=row_col, columns=col_col, values=value_col, aggfunc="sum", fill_value=0)

    plt.figure(figsize=(12, 7))
    im = plt.imshow(pivot.values, aspect="auto", cmap="YlGnBu")
    plt.colorbar(im, label=value_col)
    plt.title(title)
    plt.xlabel(col_col)
    plt.ylabel(row_col)
    plt.xticks(range(len(pivot.columns)), pivot.columns, rotation=45, ha="right")
    plt.yticks(range(len(pivot.index)), pivot.index)
    _save_current_plot(output_file)


def plot_company_product_heatmap() -> None:
    _plot_relation_heatmap(
        csv_name="company_to_product_sales.csv",
        row_col="customername",
        col_col="productline",
        value_col="total_sales",
        title="Company to Product Sales (Top 12 Companies)",
        output_file="company_product_sales_heatmap.png",
    )


def plot_country_product_heatmap() -> None:
    _plot_relation_heatmap(
        csv_name="country_to_product_sales.csv",
        row_col="country",
        col_col="productline",
        value_col="total_sales",
        title="Country to Product Sales (Top 12 Countries)",
        output_file="country_product_sales_heatmap.png",
    )


def plot_yearwise_product_grouped_bars() -> None:
    df = pd.read_csv(REPORT_DIR / "yearwise_product_sales.csv")
    pivot = df.pivot_table(index="year", columns="productline", values="total_sales", aggfunc="sum", fill_value=0)

    ax = pivot.plot(kind="bar", figsize=(12, 6))
    ax.set_title("Yearwise Product Sales")
    ax.set_xlabel("Year")
    ax.set_ylabel("Total Sales")
    plt.xticks(rotation=0)
    plt.legend(title="Product Line", bbox_to_anchor=(1.02, 1), loc="upper left")
    _save_current_plot("yearwise_product_sales_grouped_bar.png")


def main() -> None:
    _prepare_graph_dir()

    plot_city_sales()
    plot_monthly_sales_trend()
    plot_yearly_sales()
    plot_country_quantity()
    plot_company_product_heatmap()
    plot_country_product_heatmap()
    plot_yearwise_product_grouped_bars()

    print(f"Graphs saved in: {GRAPH_DIR.resolve()}")


if __name__ == "__main__":
    main()
