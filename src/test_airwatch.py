from pathlib import Path
import pandas as pd
from src.aqi_calculator import aqi_category
from src.health_advisor import get_advisory

ROOT = Path(__file__).resolve().parents[1]

def run_tests():
    assert aqi_category(25) == "Good"
    assert aqi_category(75) == "Satisfactory"
    assert aqi_category(150) == "Moderate"
    assert aqi_category(250) == "Poor"
    assert aqi_category(350) == "Very Poor"
    assert aqi_category(450) == "Severe"
    assert "disclaimer" in get_advisory(120)
    raw = ROOT / "data" / "city_day.csv"
    assert raw.exists(), "data/city_day.csv is missing"
    df = pd.read_csv(raw, nrows=5)
    assert {"City", "Date", "AQI"}.issubset(df.columns)
    print("AirWatch basic tests: ALL PASSED")

if __name__ == "__main__":
    run_tests()
