
import requests
import pandas as pd
import streamlit as st
from datetime import datetime


BENGALURU_AREAS = {
    "Whitefield": (12.9698, 77.7500),
    "Electronic City": (12.8399, 77.6770),
    "Indiranagar": (12.9784, 77.6408),
    "Marathahalli": (12.9591, 77.6974),
    "Koramangala": (12.9352, 77.6245),
    "Hebbal": (13.0358, 77.5970),
    "Jayanagar": (12.9250, 77.5938),
    "BTM Layout": (12.9166, 77.6101),
    "Yelahanka": (13.1007, 77.5963),
    "MG Road": (12.9756, 77.6067),
}


def get_aqi_category(aqi):
    if pd.isna(aqi):
        return "Unavailable"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def get_aqi_color(aqi):
    if pd.isna(aqi):
        return [128, 128, 128]
    if aqi <= 50:
        return [0, 200, 0]
    if aqi <= 100:
        return [255, 255, 0]
    if aqi <= 150:
        return [255, 126, 0]
    if aqi <= 200:
        return [255, 0, 0]
    if aqi <= 300:
        return [143, 63, 151]
    return [126, 0, 35]


@st.cache_data(ttl=900)
def get_area_aqi(area_name):
    if area_name not in BENGALURU_AREAS:
        raise ValueError(f"Unknown Bengaluru area: {area_name}")

    latitude, longitude = BENGALURU_AREAS[area_name]

    url = "https://air-quality-api.open-meteo.com/v1/air-quality"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "us_aqi,pm2_5,pm10,carbon_monoxide,"
            "nitrogen_dioxide,sulphur_dioxide,ozone"
        ),
        "timezone": "Asia/Kolkata",
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    current = data.get("current", {})

    aqi = current.get("us_aqi")

    return {
        "Area": area_name,
        "Latitude": latitude,
        "Longitude": longitude,
        "US AQI": aqi,
        "Category": get_aqi_category(aqi),
        "PM2.5": current.get("pm2_5"),
        "PM10": current.get("pm10"),
        "CO": current.get("carbon_monoxide"),
        "NO2": current.get("nitrogen_dioxide"),
        "SO2": current.get("sulphur_dioxide"),
        "Ozone": current.get("ozone"),
        "Reading Time": current.get("time"),
        "Color": get_aqi_color(aqi),
    }


def get_bengaluru_area_readings(area_names=None):
    if area_names is None:
        area_names = list(BENGALURU_AREAS.keys())

    records = []
    errors = []

    for area in area_names:
        try:
            records.append(get_area_aqi(area))
        except Exception as error:
            errors.append(f"{area}: {error}")

    dataframe = pd.DataFrame(records)

    if not dataframe.empty:
        dataframe = dataframe.sort_values(
            "US AQI",
            ascending=False,
            na_position="last"
        ).reset_index(drop=True)

    return dataframe, errors
