import pandas as pd


def sales_statistics(csv_path: str = "cleaned_data.csv") -> dict:
    """Return a full statistical summary for the sales column."""
    df = pd.read_csv(csv_path)
    sales = pd.to_numeric(df["sales"], errors="coerce").dropna()

    if sales.empty:
        raise ValueError("No valid numeric values found in 'sales' column.")

    modes = [float(x) for x in sales.mode().tolist()]

    return {
        "count": int(sales.count()),
        "mean": float(sales.mean()),
        "median": float(sales.median()),
        "mode": modes,
        "std_deviation": float(sales.std()),
        "variance": float(sales.var()),
        "min": float(sales.min()),
        "q1_25_percent": float(sales.quantile(0.25)),
        "q3_75_percent": float(sales.quantile(0.75)),
        "max": float(sales.max()),
        "range": float(sales.max() - sales.min()),
    }


if __name__ == "__main__":
    stats = sales_statistics("cleaned_data.csv")
    print("Sales Statistics")
    print(f"Count          : {stats['count']}")
    print(f"Mean   : {stats['mean']}")
    print(f"Median : {stats['median']}")
    print(f"Mode   : {stats['mode']}")
    print(f"Std Dev        : {stats['std_deviation']}")
    print(f"Variance       : {stats['variance']}")
    print(f"Min            : {stats['min']}")
    print(f"Q1 (25%)       : {stats['q1_25_percent']}")
    print(f"Q3 (75%)       : {stats['q3_75_percent']}")
    print(f"Max            : {stats['max']}")
    print(f"Range          : {stats['range']}")
