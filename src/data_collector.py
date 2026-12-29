"""Optional live AQI collector using Open-Meteo air-quality API.

This API provides modeled/forecast air-quality data for coordinates; it is not
an official CPCB monitoring-station feed. Live integration is deliberately
separate from the historical Kaggle dataset.
"""
import requests

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

def fetch_air_quality(latitude, longitude):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "pm2_5,pm10,nitrogen_dioxide,ozone,carbon_monoxide",
        "forecast_days": 1,
        "timezone": "auto"
    }
    response = requests.get(URL, params=params, timeout=20)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    # Bengaluru approximate city-centre coordinates.
    data = fetch_air_quality(12.9716, 77.5946)
    print(data)
