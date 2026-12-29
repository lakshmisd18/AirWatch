from pathlib import Path
import pandas as pd

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "city_day.csv"

def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Place city_day.csv here: {DATA_FILE}")
    df = pd.read_csv(DATA_FILE)
    print("\nAIRWATCH DATASET INSPECTION")
    print("=" * 55)
    print(f"Rows: {len(df):,} | Columns: {len(df.columns)}")
    print("\nColumns:\n", list(df.columns))
    print("\nFirst 5 rows:\n", df.head().to_string(index=False))
    print("\nMissing values:\n", df.isna().sum().sort_values(ascending=False).to_string())
    if "City" in df:
        print("\nCities:", df["City"].nunique())
        print(df["City"].value_counts().to_string())
    if "Date" in df:
        dates = pd.to_datetime(df["Date"], errors="coerce")
        print("\nDate range:", dates.min(), "to", dates.max())
    if "AQI" in df:
        print("\nAQI summary:\n", pd.to_numeric(df["AQI"], errors="coerce").describe())
if __name__ == "__main__":
    main()
