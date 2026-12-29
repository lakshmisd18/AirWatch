
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data" / "city_day.csv"
OUTPUT_FILE = ROOT / "data" / "processed_data.csv"
EXCLUDED_FILE = ROOT / "data" / "excluded_aqi_records.csv"

POLLUTANTS = [
    "PM2.5", "PM10", "NO", "NO2", "NOx",
    "NH3", "CO", "SO2", "O3",
    "Benzene", "Toluene", "Xylene"
]

print("\nAIRWATCH - IMPROVED DATA PROCESSING")
print("=" * 55)

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

# Validate required columns
required = ["City", "Date", "AQI"]
missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

# Standardize values
df["City"] = df["City"].astype("string").str.strip()
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")

for column in POLLUTANTS:
    if column in df.columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

# Remove rows without essential identifiers
df = df.dropna(subset=["City", "Date"])

# Remove duplicate city/date records
df = df.sort_values(["City", "Date"])
df = df.drop_duplicates(
    subset=["City", "Date"],
    keep="first"
)

# Save invalid AQI records separately
invalid_mask = (
    df["AQI"].isna()
    | (df["AQI"] < 0)
    | (df["AQI"] > 500)
)

excluded = df.loc[invalid_mask].copy()
excluded["Exclusion_Reason"] = "Missing or outside AQI range 0-500"
excluded.to_csv(EXCLUDED_FILE, index=False)

# Keep only valid Indian AQI readings
clean = df.loc[
    df["AQI"].between(0, 500)
].copy()

clean = clean.sort_values(["City", "Date"])

# Create a calendar-next-day target using an exact date match
targets = clean[["City", "Date", "AQI"]].copy()
targets["Date"] = targets["Date"] - pd.Timedelta(days=1)
targets = targets.rename(
    columns={"AQI": "Next_Day_AQI"}
)

# Merge tomorrow's AQI onto today's observations
processed = clean.merge(
    targets,
    on=["City", "Date"],
    how="inner",
    validate="one_to_one"
)

processed["Next_Day_Date"] = (
    processed["Date"] + pd.Timedelta(days=1)
)

# Add useful calendar features
processed["Month"] = processed["Date"].dt.month
processed["Day"] = processed["Date"].dt.day
processed["DayOfWeek"] = processed["Date"].dt.dayofweek

# Retain only available pollutant columns
available_pollutants = [
    c for c in POLLUTANTS if c in processed.columns
]

feature_columns = [
    "City", "AQI", "Month", "Day", "DayOfWeek"
] + available_pollutants

output_columns = (
    feature_columns
    + ["Date", "Next_Day_Date", "Next_Day_AQI"]
)

processed = processed[output_columns].copy()

processed = processed.sort_values(
    ["Date", "City"]
).reset_index(drop=True)

# Save
processed.to_csv(OUTPUT_FILE, index=False)

print("\nPROCESSING RESULTS")
print("-" * 55)
print("Original records:", len(df))
print("Valid AQI records:", len(clean))
print("Excluded records:", len(excluded))
print("Valid next-calendar-day pairs:", len(processed))
print("Cities:", processed["City"].nunique())

if not processed.empty:
    print(
        "Training target date range:",
        processed["Next_Day_Date"].min().date(),
        "to",
        processed["Next_Day_Date"].max().date()
    )

print("\nTARGET DEFINITION:")
print("AQI on the following calendar day for the same city.")

print("\nFEATURE COLUMNS:")
print(feature_columns)

print("\nOUTPUT FILES:")
print(OUTPUT_FILE)
print(EXCLUDED_FILE)

if processed.empty:
    raise ValueError(
        "No valid consecutive-day AQI pairs were found."
    )

print("\nDATA PROCESSING COMPLETED SUCCESSFULLY")
