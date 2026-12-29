
from urllib.request import urlopen
from urllib.parse import urlencode
import json
import pandas as pd
import streamlit as st


def fetch_json(url, params):
    request_url = url + "?" + urlencode(params)

    try:
        with urlopen(request_url, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        raise RuntimeError(f"Unable to retrieve air-quality data: {error}")


@st.cache_data(ttl=900, show_spinner=False)
def get_city_coordinates(city):
    data = fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {
            "name": city,
            "count": 10,
            "language": "en",
            "format": "json"
        }
    )

    results = data.get("results", [])

    indian_results = [
        item for item in results
        if item.get("country_code") == "IN"
    ]

    if not indian_results:
        raise ValueError(f"Could not find {city} in India.")

    place = indian_results[0]

    return {
        "name": place.get("name", city),
        "state": place.get("admin1", ""),
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "timezone": place.get("timezone", "Asia/Kolkata")
    }


@st.cache_data(ttl=900, show_spinner=False)
def get_live_air_quality(city):
    location = get_city_coordinates(city)

    data = fetch_json(
        "https://air-quality-api.open-meteo.com/v1/air-quality",
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": (
                "us_aqi,european_aqi,pm10,pm2_5,"
                "carbon_monoxide,nitrogen_dioxide,"
                "sulphur_dioxide,ozone"
            ),
            "hourly": (
                "us_aqi,pm10,pm2_5,nitrogen_dioxide,"
                "sulphur_dioxide,ozone"
            ),
            "forecast_days": 2,
            "timezone": "auto"
        }
    )

    current = data.get("current", {})

    if not current:
        raise ValueError("The API did not return current conditions.")

    return {
        "location": location,
        "current": current,
        "hourly": data.get("hourly", {}),
        "units": data.get("current_units", {}),
        "hourly_units": data.get("hourly_units", {})
    }


def get_us_aqi_category(aqi):
    if aqi is None:
        return "Unavailable"

    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi <= 200:
        return "Unhealthy"
    elif aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def make_hourly_dataframe(hourly):
    if not hourly or "time" not in hourly:
        return pd.DataFrame()

    frame = pd.DataFrame(hourly)
    frame["time"] = pd.to_datetime(frame["time"], errors="coerce")
    frame = frame.dropna(subset=["time"])

    return frame
