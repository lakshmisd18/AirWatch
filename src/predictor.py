
from pathlib import Path
import joblib
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

DATA_FILE = ROOT / "data" / "city_day.csv"
MODEL_FILE = ROOT / "models" / "aqi_model.pkl"


def load_model():
    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            "Trained model not found. Run: python src/train_model.py"
        )

    package = joblib.load(MODEL_FILE)

    if not isinstance(package, dict) or "pipeline" not in package:
        raise ValueError("Model file has an unexpected format.")

    return package


def load_latest_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    df = pd.read_csv(DATA_FILE)

    if "City" not in df.columns or "Date" not in df.columns:
        raise ValueError("Dataset must contain City and Date columns.")

    df["City"] = df["City"].astype("string").str.strip()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")

    df = df.dropna(subset=["City", "Date", "AQI"])
    df = df[df["AQI"].between(0, 500)].copy()

    df = df.sort_values(["City", "Date"])
    df = df.drop_duplicates(["City", "Date"], keep="last")

    df["Month"] = df["Date"].dt.month
    df["Day"] = df["Date"].dt.day
    df["DayOfWeek"] = df["Date"].dt.dayofweek

    return df


def predict_city(city):
    package = load_model()
    metadata = package["metadata"]
    model = package["pipeline"]

    df = load_latest_data()

    matching = df[
        df["City"].str.casefold() == str(city).strip().casefold()
    ]

    if matching.empty:
        available = sorted(df["City"].dropna().unique().tolist())
        raise ValueError(
            f"City '{city}' was not found. Available cities: "
            + ", ".join(available)
        )

    latest = matching.sort_values("Date").iloc[-1]
    feature_columns = metadata["feature_columns"]

    input_data = pd.DataFrame([{
        column: latest[column] if column in latest.index else np.nan
        for column in feature_columns
    }])

    prediction = float(model.predict(input_data)[0])
    prediction = float(np.clip(prediction, 0, 500))

    predicted_date = latest["Date"] + pd.Timedelta(days=1)

    return {
        "city": str(latest["City"]),
        "source_date": latest["Date"].strftime("%Y-%m-%d"),
        "prediction_date": predicted_date.strftime("%Y-%m-%d"),
        "latest_aqi": round(float(latest["AQI"]), 2),
        "predicted_aqi": round(prediction, 2),
        "category": get_aqi_category(prediction),
        "model": metadata["model_name"],
        "model_mae": metadata["metrics"][metadata["model_name"]]["MAE"],
        "data_warning": (
            "This prediction uses historical dataset records. "
            "The dataset ends on 2020-07-01 and is not live AQI data."
        ),
        "target_definition": metadata["target_definition"]
    }


def get_aqi_category(aqi):
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Satisfactory"
    elif aqi <= 200:
        return "Moderate"
    elif aqi <= 300:
        return "Poor"
    elif aqi <= 400:
        return "Very Poor"
    else:
        return "Severe"


def get_available_cities():
    df = load_latest_data()
    return sorted(df["City"].dropna().unique().tolist())


if __name__ == "__main__":
    print("\nAIRWATCH - NEXT DAY AQI PREDICTION")
    print("=" * 55)

    try:
        cities = get_available_cities()
        print("\nAvailable cities:")
        for city in cities:
            print("-", city)

        selected_city = "Ahmedabad"

        result = predict_city(selected_city)

        print("\nPREDICTION RESULT")
        print("-" * 55)

        for key, value in result.items():
            print(f"{key}: {value}")

        print("\nPREDICTION COMPLETED SUCCESSFULLY")

    except Exception as error:
        print("\nPREDICTION FAILED")
        print(error)
        raise
