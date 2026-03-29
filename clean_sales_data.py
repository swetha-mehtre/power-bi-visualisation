import json
import re
from pathlib import Path

import numpy as np
import pandas as pd


INPUT_CSV = Path("sales_data_sample.csv")
OUTPUT_CSV = Path("cleaned_data.csv")
LOG_FILE = Path("cleaning_log.json")


PLACE_ABBREVIATIONS = {
    "AL": "Alabama",
    "AK": "Alaska",
    "AZ": "Arizona",
    "AR": "Arkansas",
    "CA": "California",
    "CO": "Colorado",
    "CT": "Connecticut",
    "DE": "Delaware",
    "FL": "Florida",
    "GA": "Georgia",
    "HI": "Hawaii",
    "ID": "Idaho",
    "IL": "Illinois",
    "IN": "Indiana",
    "IA": "Iowa",
    "KS": "Kansas",
    "KY": "Kentucky",
    "LA": "Louisiana",
    "ME": "Maine",
    "MD": "Maryland",
    "MA": "Massachusetts",
    "MI": "Michigan",
    "MN": "Minnesota",
    "MS": "Mississippi",
    "MO": "Missouri",
    "MT": "Montana",
    "NE": "Nebraska",
    "NV": "Nevada",
    "NH": "New Hampshire",
    "NJ": "New Jersey",
    "NM": "New Mexico",
    "NY": "New York",
    "NC": "North Carolina",
    "ND": "North Dakota",
    "OH": "Ohio",
    "OK": "Oklahoma",
    "OR": "Oregon",
    "PA": "Pennsylvania",
    "RI": "Rhode Island",
    "SC": "South Carolina",
    "SD": "South Dakota",
    "TN": "Tennessee",
    "TX": "Texas",
    "UT": "Utah",
    "VT": "Vermont",
    "VA": "Virginia",
    "WA": "Washington",
    "WV": "West Virginia",
    "WI": "Wisconsin",
    "WY": "Wyoming",
    "DC": "District of Columbia",
    "BC": "British Columbia",
    "NSW": "New South Wales",
    "NYC": "New York City",
}


def to_snake_case(name: str) -> str:
    """Convert a column name to lowercase snake_case."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    name = re.sub(r"_+", "_", name)
    return name.strip("_")


def normalize_phone(value: object) -> object:
    """Keep digits and optional leading plus in phone numbers."""
    if pd.isna(value):
        return np.nan

    phone = str(value).strip()
    if not phone:
        return np.nan

    has_plus = phone.startswith("+")
    digits = re.sub(r"\D", "", phone)
    if not digits:
        return np.nan
    return f"+{digits}" if has_plus else digits


def normalize_status(value: object) -> object:
    """Standardize status categories to title-cased canonical values."""
    if pd.isna(value):
        return np.nan

    normalized = str(value).strip().lower()
    mapping = {
        "shipped": "Shipped",
        "cancelled": "Cancelled",
        "in process": "In Process",
        "on hold": "On Hold",
        "resolved": "Resolved",
        "disputed": "Disputed",
    }
    return mapping.get(normalized, str(value).strip().title())


def normalize_deal_size(value: object) -> object:
    if pd.isna(value):
        return np.nan
    normalized = str(value).strip().lower()
    mapping = {"small": "Small", "medium": "Medium", "large": "Large"}
    return mapping.get(normalized, str(value).strip().title())


def normalize_territory(value: object, country: object) -> object:
    """Normalize territory and recover known missing values based on country."""
    country_value = str(country).strip() if pd.notna(country) else ""

    if pd.isna(value) or not str(value).strip():
        fallback = {
            "USA": "NA",
            "Canada": "NA",
            "Japan": "Japan",
            "Australia": "APAC",
            "New Zealand": "APAC",
        }
        return fallback.get(country_value, np.nan)

    normalized = str(value).strip().upper()
    mapping = {
        "NA": "NA",
        "EMEA": "EMEA",
        "APAC": "APAC",
        "JAPAN": "Japan",
    }
    return mapping.get(normalized, str(value).strip())


def normalize_place_name(value: object) -> object:
    """Expand known place abbreviations and normalize place names."""
    if pd.isna(value):
        return np.nan

    text = str(value).strip()
    if not text:
        return np.nan

    compact = text.replace(".", "").strip()
    upper_compact = compact.upper()

    if upper_compact in PLACE_ABBREVIATIONS:
        return PLACE_ABBREVIATIONS[upper_compact]

    return compact.title()


def summarize(df: pd.DataFrame, label: str) -> dict:
    """Collect a compact data quality summary."""
    summary = {
        "label": label,
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_total": int(df.isna().sum().sum()),
        "missing_by_column": {
            k: int(v)
            for k, v in df.isna().sum().sort_values(ascending=False).items()
            if int(v) > 0
        },
    }

    if "status" in df.columns:
        summary["status_values"] = sorted(df["status"].dropna().astype(str).unique().tolist())
    if "territory" in df.columns:
        summary["territory_values"] = sorted(df["territory"].dropna().astype(str).unique().tolist())

    return summary


def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    transform_log: dict[str, object] = {}

    original_columns = df.columns.tolist()
    df.columns = [to_snake_case(c) for c in df.columns]
    transform_log["column_standardization"] = {
        "before": original_columns,
        "after": df.columns.tolist(),
    }

    text_cols = df.select_dtypes(include=["object"]).columns.tolist()
    for col in text_cols:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # Parse dates safely and capture failures.
    if "orderdate" in df.columns:
        parsed_dates = pd.to_datetime(df["orderdate"], errors="coerce")
        transform_log["invalid_orderdate_rows"] = int(parsed_dates.isna().sum())
        df["orderdate"] = parsed_dates

    numeric_cols = [
        "ordernumber",
        "quantityordered",
        "priceeach",
        "orderlinenumber",
        "sales",
        "qtr_id",
        "month_id",
        "year_id",
        "msrp",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove exact duplicate rows.
    before_dedup = len(df)
    df = df.drop_duplicates().copy()
    transform_log["duplicates_removed"] = int(before_dedup - len(df))

    # Remove rows with invalid required identifiers.
    required_cols = ["ordernumber", "productcode", "customername"]
    available_required = [c for c in required_cols if c in df.columns]
    before_required = len(df)
    if available_required:
        df = df.dropna(subset=available_required).copy()
        for col in available_required:
            if df[col].dtype == "object":
                df = df[df[col].astype(str).str.strip() != ""].copy()
    transform_log["rows_removed_missing_required"] = int(before_required - len(df))

    # Business-rule filter: quantity, price and sales should not be negative.
    non_negative_cols = ["quantityordered", "priceeach", "sales", "msrp"]
    removed_negative_total = 0
    for col in non_negative_cols:
        if col in df.columns:
            before_non_negative = len(df)
            df = df[(df[col].isna()) | (df[col] >= 0)].copy()
            removed_negative_total += before_non_negative - len(df)
    transform_log["rows_removed_negative_values"] = int(removed_negative_total)

    # Fill missing categorical values with stable defaults.
    if "status" in df.columns:
        df["status"] = df["status"].apply(normalize_status)
        status_mode = df["status"].mode(dropna=True)
        status_default = status_mode.iloc[0] if not status_mode.empty else "Unknown"
        df["status"] = df["status"].fillna(status_default)
        transform_log["status_default_used"] = status_default

    if "dealsize" in df.columns:
        df["dealsize"] = df["dealsize"].apply(normalize_deal_size)
        size_mode = df["dealsize"].mode(dropna=True)
        size_default = size_mode.iloc[0] if not size_mode.empty else "Unknown"
        df["dealsize"] = df["dealsize"].fillna(size_default)
        transform_log["dealsize_default_used"] = size_default

    if "territory" in df.columns:
        country_series = df["country"] if "country" in df.columns else pd.Series([np.nan] * len(df), index=df.index)
        df["territory"] = [normalize_territory(t, c) for t, c in zip(df["territory"], country_series)]

    # Normalize state/city abbreviations such as CA, MA, NYC into full names.
    if "state" in df.columns:
        df["state"] = df["state"].apply(normalize_place_name)
    if "city" in df.columns:
        df["city"] = df["city"].apply(normalize_place_name)

    # Normalize phones into a consistent machine-friendly format.
    if "phone" in df.columns:
        df["phone_clean"] = df["phone"].apply(normalize_phone)

    # Postal code cleanup keeps alphanumeric values while preserving country formats.
    if "postalcode" in df.columns:
        df["postalcode"] = (
            df["postalcode"]
            .replace("", np.nan)
            .astype("string")
            .str.strip()
            .str.upper()
        )

    # Outlier handling on sales using IQR capping.
    if "sales" in df.columns and df["sales"].notna().any():
        q1 = df["sales"].quantile(0.25)
        q3 = df["sales"].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = ((df["sales"] < lower) | (df["sales"] > upper)).sum()
        df["sales"] = df["sales"].clip(lower=lower, upper=upper)
        transform_log["sales_outliers_capped"] = int(outliers)
        transform_log["sales_iqr_bounds"] = {"lower": float(lower), "upper": float(upper)}

    # Restore integer dtypes where appropriate.
    int_cols = ["ordernumber", "quantityordered", "orderlinenumber", "qtr_id", "month_id", "year_id", "msrp"]
    for col in int_cols:
        if col in df.columns:
            df[col] = df[col].round().astype("Int64")

    return df, transform_log


def main() -> None:
    # Keep NA territory values as literal strings while still handling blank cells as null.
    df_raw = pd.read_csv(
        INPUT_CSV,
        encoding="latin1",
        keep_default_na=False,
        na_values=["", "NULL", "N/A", "null", "NaN"],
    )

    before_summary = summarize(df_raw, label="before_cleaning")
    df_clean, transform_log = clean_data(df_raw.copy())
    after_summary = summarize(df_clean, label="after_cleaning")

    df_clean.to_csv(OUTPUT_CSV, index=False)

    with LOG_FILE.open("w", encoding="utf-8") as fp:
        json.dump(
            {
                "before": before_summary,
                "after": after_summary,
                "transformations": transform_log,
            },
            fp,
            indent=2,
            default=str,
        )

    print("=== BEFORE SUMMARY ===")
    print(json.dumps(before_summary, indent=2))
    print("\n=== AFTER SUMMARY ===")
    print(json.dumps(after_summary, indent=2))
    print("\n=== CLEANED SAMPLE (HEAD) ===")
    print(df_clean.head().to_string(index=False))
    print(f"\nCleaned file written to: {OUTPUT_CSV.resolve()}")
    print(f"Transformation log written to: {LOG_FILE.resolve()}")


if __name__ == "__main__":
    main()
