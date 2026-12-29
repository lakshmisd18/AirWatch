
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "city_day.csv"
ISSUES_FILE = ROOT / "data" / "aqi_quality_issues.csv"
SUMMARY_FILE = ROOT / "data" / "aqi_quality_summary.csv"

print("\n" + "=" * 60)
print("AIRWATCH - DATA QUALITY VALIDATION")
print("=" * 60)

if not DATA_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

df = pd.read_csv(DATA_FILE)

required = ["City", "Date", "AQI", "AQI_Bucket"]
missing_columns = [c for c in required if c not in df.columns]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")

issues = []

def record_issue(mask, issue_name):
    selected = df.loc[mask].copy()
    if not selected.empty:
        selected["Quality_Issue"] = issue_name
        issues.append(selected)

# 1. Missing important values
record_issue(df["City"].isna(), "Missing city")
record_issue(df["Date"].isna(), "Invalid or missing date")
record_issue(df["AQI"].isna(), "Missing or invalid AQI")

# 2. AQI outside the standard Indian AQI range
record_issue(df["AQI"] < 0, "Negative AQI")
record_issue(df["AQI"] > 500, "AQI above 500 - investigate")

# 3. Duplicate city and date records
duplicate_mask = df.duplicated(
    subset=["City", "Date"], keep=False
)
record_issue(duplicate_mask, "Duplicate city-date record")

# 4. Negative pollutant readings
pollutants = [
    "PM2.5", "PM10", "NO", "NO2", "NOx",
    "NH3", "CO", "SO2", "O3",
    "Benzene", "Toluene", "Xylene"
]

for column in pollutants:
    if column in df.columns:
        values = pd.to_numeric(df[column], errors="coerce")
        record_issue(
            values < 0,
            f"Negative pollutant value: {column}"
        )

# 5. AQI category consistency check
def expected_bucket(value):
    if pd.isna(value):
        return None
    if value <= 50:
        return "Good"
    if value <= 100:
        return "Satisfactory"
    if value <= 200:
        return "Moderate"
    if value <= 300:
        return "Poor"
    if value <= 400:
        return "Very Poor"
    return "Severe"

expected = df["AQI"].apply(expected_bucket)
actual = df["AQI_Bucket"].astype("string").str.strip()

category_mismatch = (
    df["AQI"].notna()
    & actual.notna()
    & (expected != actual)
)
record_issue(
    category_mismatch,
    "AQI bucket does not match AQI value"
)

# Combine and save flagged records
if issues:
    issue_df = pd.concat(issues, ignore_index=True)
    issue_df = issue_df.drop_duplicates(
        subset=["City", "Date", "Quality_Issue"]
    )
    issue_df.to_csv(ISSUES_FILE, index=False)
else:
    issue_df = pd.DataFrame()
    print("\nNo quality issues found.")

# Summary
summary = {
    "Total records": len(df),
    "Total cities": df["City"].nunique(),
    "Start date": str(df["Date"].min().date()),
    "End date": str(df["Date"].max().date()),
    "Missing AQI": int(df["AQI"].isna().sum()),
    "AQI below zero": int((df["AQI"] < 0).sum()),
    "AQI above 500": int((df["AQI"] > 500).sum()),
    "Duplicate city-date records": int(duplicate_mask.sum()),
    "Flagged issue rows": len(issue_df),
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["Metric", "Value"]
)
summary_df.to_csv(SUMMARY_FILE, index=False)

print("\nDATA QUALITY SUMMARY")
print("-" * 60)

for key, value in summary.items():
    print(f"{key}: {value}")

print("\nAQI DISTRIBUTION")
print(df["AQI"].describe())

print("\nAQI CATEGORY COUNTS")
print(df["AQI_Bucket"].value_counts(dropna=False))

if not issue_df.empty:
    print("\nISSUE COUNTS")
    print(issue_df["Quality_Issue"].value_counts())

print("\nFILES CREATED")
print(f"Issues: {ISSUES_FILE}")
print(f"Summary: {SUMMARY_FILE}")

print("\nIMPORTANT:")
print("Original dataset was NOT modified.")
print("Flagged records have NOT been automatically deleted.")
print("\nDATA VALIDATION COMPLETED")
