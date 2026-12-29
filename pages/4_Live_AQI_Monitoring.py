
import streamlit as st
import pandas as pd

from src.live_air_quality import (
    get_live_air_quality,
    get_us_aqi_category,
    make_hourly_dataframe
)
from src.predictor import get_available_cities
from src.ui_theme import apply_theme

st.set_page_config(
    page_title="Live AQI Monitoring | AirWatch",
    page_icon="🌍",
    layout="wide"
)

apply_theme()

st.title("🌍 Live AQI Monitoring")
st.caption("Current model-based air-quality conditions and hourly trends")

st.info(
    "Live data is supplied by Open-Meteo atmospheric models. "
    "It is not a direct reading from a CPCB monitoring station. "
    "The AQI displayed is US AQI, not Indian CPCB National AQI."
)

try:
    cities = get_available_cities()

    default_city = "Bengaluru" if "Bengaluru" in cities else cities[0]

    col1, col2 = st.columns([3, 1])

    with col1:
        selected_city = st.selectbox(
            "Select monitoring city",
            cities,
            index=cities.index(default_city)
        )

    with col2:
        st.write("")
        st.write("")
        refresh = st.button("🔄 Refresh Data", use_container_width=True)

    if refresh:
        get_live_air_quality.clear()

    with st.spinner("Fetching live air-quality information..."):
        result = get_live_air_quality(selected_city)

    current = result["current"]
    location = result["location"]
    units = result["units"]

    st.divider()

    st.subheader(f"Air Quality in {location['name']}")

    if location["state"]:
        st.caption(location["state"] + ", India")

    st.caption(f"Model timestamp: {current.get('time', 'Unavailable')}")

    aqi = current.get("us_aqi")

    if aqi is not None:
        st.metric(
            "Current US AQI",
            round(aqi),
            get_us_aqi_category(aqi)
        )
    else:
        st.warning("Current US AQI is unavailable.")

    st.subheader("Pollutant Concentrations")

    pollutant_info = [
        ("PM2.5", "pm2_5"),
        ("PM10", "pm10"),
        ("Nitrogen Dioxide", "nitrogen_dioxide"),
        ("Sulphur Dioxide", "sulphur_dioxide"),
        ("Ozone", "ozone"),
        ("Carbon Monoxide", "carbon_monoxide")
    ]

    pollutant_columns = st.columns(3)

    for index, (label, key) in enumerate(pollutant_info):
        value = current.get(key)
        unit = units.get(key, "")

        with pollutant_columns[index % 3]:
            if value is not None:
                st.metric(label, f"{value:.2f} {unit}")
            else:
                st.metric(label, "Unavailable")

    st.divider()

    st.subheader("📈 Hourly Air Quality Trend")

    hourly_df = make_hourly_dataframe(result.get("hourly", {}))

    if hourly_df.empty:
        st.warning("The API did not return hourly data.")
    else:
        hourly_df = hourly_df.copy()

        # Convert hourly measurements into numeric values.
        measurement_columns = [
            "us_aqi",
            "pm2_5",
            "pm10",
            "nitrogen_dioxide",
            "sulphur_dioxide",
            "ozone"
        ]

        for column in measurement_columns:
            if column in hourly_df.columns:
                hourly_df[column] = pd.to_numeric(
                    hourly_df[column],
                    errors="coerce"
                )

        # Keep the next 24 available hourly records.
        hourly_df = hourly_df.sort_values("time").head(24)

        # AQI chart
        st.markdown("#### Hourly US AQI")

        if "us_aqi" in hourly_df.columns:
            aqi_chart = hourly_df[["time", "us_aqi"]].dropna()

            if not aqi_chart.empty:
                aqi_chart = aqi_chart.set_index("time")
                aqi_chart.columns = ["US AQI"]

                st.line_chart(
                    aqi_chart,
                    y="US AQI",
                    height=350
                )
            else:
                st.warning("No valid hourly US AQI readings were returned.")
        else:
            st.warning("Hourly US AQI is unavailable.")

        # PM2.5 chart
        st.markdown("#### Hourly PM2.5")

        if "pm2_5" in hourly_df.columns:
            pm_chart = hourly_df[["time", "pm2_5"]].dropna()

            if not pm_chart.empty:
                pm_chart = pm_chart.set_index("time")
                pm_chart.columns = ["PM2.5 (µg/m³)"]

                st.line_chart(
                    pm_chart,
                    y="PM2.5 (µg/m³)",
                    height=350
                )
            else:
                st.warning("No valid hourly PM2.5 readings were returned.")
        else:
            st.warning("Hourly PM2.5 is unavailable.")

        # Hourly data table
        st.markdown("#### Hourly Readings")

        display_columns = {
            "time": "Date and Time",
            "us_aqi": "US AQI",
            "pm2_5": "PM2.5",
            "pm10": "PM10",
            "nitrogen_dioxide": "NO2",
            "sulphur_dioxide": "SO2",
            "ozone": "Ozone"
        }

        available_columns = [
            column for column in display_columns
            if column in hourly_df.columns
        ]

        table = hourly_df[available_columns].rename(
            columns=display_columns
        )

        st.dataframe(
            table,
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    st.subheader("Data Source and Limitations")

    st.write("**Provider:** Open-Meteo Air Quality API")
    st.write("**Model:** CAMS atmospheric composition forecasts")
    st.write("**Application cache:** 15 minutes")
    st.write("**Location:** Approximate city-level model grid")
    st.write("**AQI standard:** US AQI")

    st.caption(
        "Modelled readings may differ from ground monitoring stations. "
        "Use official CPCB readings for regulatory and public-health decisions."
    )

except Exception as error:
    st.error(f"Unable to load live air-quality data: {error}")
    st.exception(error)
