import pandas as pd


INPUT_FILE = "cleaned_data.csv"
OUTPUT_FILE = "cleaned_data_updated.csv"


STATE_ABBREVIATIONS = {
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


def normalize_place_name(value: object) -> object:
    """Expand known place abbreviations and normalize title casing."""
    if pd.isna(value):
        return pd.NA

    text = str(value).strip()
    if not text:
        return pd.NA

    # Remove periods so values like "C.A." can still map to "California".
    compact = text.replace(".", "").strip()
    upper_compact = compact.upper()

    if upper_compact in STATE_ABBREVIATIONS:
        return STATE_ABBREVIATIONS[upper_compact]

    return compact.title()


def main() -> None:
    df = pd.read_csv(INPUT_FILE, keep_default_na=False)

    required_columns = {"orderdate", "state", "city"}
    missing_required = sorted(required_columns - set(df.columns))
    if missing_required:
        raise ValueError(f"Missing required columns: {missing_required}")

    # Enforce a valid date column and store in ISO format for compatibility.
    df["orderdate"] = pd.to_datetime(df["orderdate"], errors="coerce")
    df = df[df["orderdate"].notna()].copy()
    df["orderdate"] = df["orderdate"].dt.strftime("%Y-%m-%d")

    # Normalize blanks in state/city to proper missing values for filling logic.
    df["state"] = df["state"].replace("", pd.NA)
    df["city"] = df["city"].replace("", pd.NA)

    # Expand short forms like CA/MA and normalize casing in both columns.
    df["state"] = df["state"].apply(normalize_place_name)
    df["city"] = df["city"].apply(normalize_place_name)

    # Build city -> most frequent state mapping from available valid rows.
    city_state_map = (
        df.loc[df["city"].notna() & df["state"].notna(), ["city", "state"]]
        .groupby("city")["state"]
        .agg(lambda s: s.mode().iat[0])
        .to_dict()
    )

    # Fill missing state values using city mapping.
    missing_state_mask = df["state"].isna() & df["city"].notna()
    df.loc[missing_state_mask, "state"] = df.loc[missing_state_mask, "city"].map(city_state_map)

    # If still missing, use city name directly to keep state aligned with city entries.
    still_missing_state = df["state"].isna() & df["city"].notna()
    df.loc[still_missing_state, "state"] = df.loc[still_missing_state, "city"]

    # Re-normalize filled values to guarantee full names after all updates.
    df["state"] = df["state"].apply(normalize_place_name)
    df["city"] = df["city"].apply(normalize_place_name)


    columns_to_drop = [
        "ordernumber",
        "orderlinenumber",
        "qtr_id",
        "msrp",
        "productcode",
        "phone",
        "addressline1",
        "addressline2",
        "postalcode",
        "territory",
        "contactfirstname",
        "contactlastname",
        "phone_clean",
    ]

    existing_drop_cols = [c for c in columns_to_drop if c in df.columns]
    df = df.drop(columns=existing_drop_cols)

    df.to_csv(OUTPUT_FILE, index=False)

    print(f"Updated {OUTPUT_FILE} written successfully.")
    print(f"Dropped columns: {existing_drop_cols}")
    print(f"Remaining columns: {df.columns.tolist()}")
    print(f"Remaining missing values in state: {int(df['state'].isna().sum())}")
    print(f"Remaining invalid orderdate values: {int(pd.to_datetime(df['orderdate'], errors='coerce').isna().sum())}")


if __name__ == "__main__":
    main()
