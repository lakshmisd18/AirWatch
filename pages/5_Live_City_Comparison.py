
import streamlit as st
import pandas as pd

from src.live_air_quality import (
    get_live_air_quality,
    get_us_aqi_category
)
from src.predictor import get_available_cities
from src.ui_theme import apply_theme

st.set_page_config(
    page_title="Live City Comparison | AirWatch",
    page_icon="🏙️",
    layout="wide"
)

apply_theme()

st.title("🏙️ Live City Comparison")
st.caption("Compare air quality across multiple Indian cities")

st.info(
    "This comparison uses Open-Meteo model-based US AQI readings. "
    "These are not direct CPCB monitoring-station measurements."
)

try:
    cities = get_available_cities()

    default_cities = [
        city for city in ["Bengaluru", "Delhi", "Mumbai"]
        if city in cities
    ]

    selected_cities = st.multiselect(
        "Select cities to compare",
        options=cities,
        default=default_cities,
        max_selections=10
    )

    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption("Select at least two cities for a comparison.")

    with col2:
        refresh = st.button(
            "🔄 Refresh Comparison",
            use_container_width=True
        )

    if refresh:
        get_live_air_quality.clear()

    if len(selected_cities) < 2:
        st.warning("Please select at least two cities.")
        st.stop()

    records = []
    errors = []

    progress = st.progress(0)
    status = st.empty()

    for index, city in enumerate(selected_cities):
        status.write(f"Fetching data for {city}...")

        try:
            result = get_live_air_quality(city)
            current = result["current"]
            units = result["units"]

            records.append({
                "City": result["location"]["name"],
                "US AQI": current.get("us_aqi"),
                "AQI Category": get_us_aqi_category(
                    current.get("us_aqi")
                ),
                "PM2.5": current.get("pm2_5"),
                "PM10": current.get("pm10"),
                "NO2": current.get("nitrogen_dioxide"),
                "SO2": current.get("sulphur_dioxide"),
                "Ozone": current.get("ozone"),
                "Model Time": current.get("time", "Unavailable"),
                "AQI Unit": units.get("us_aqi", ""),
                "PM2.5 Unit": units.get("pm2_5", "")
            })

        except Exception as error:
            errors.append(f"{city}: {error}")

        progress.progress((index + 1) / len(selected_cities))

    progress.empty()
    status.empty()

    if errors:
        with st.expander("Cities with data retrieval errors"):
            for error in errors:
                st.write(error)

    if not records:
        st.error("No city data could be retrieved.")
        st.stop()

    df = pd.DataFrame(records)

    st.divider()

    st.subheader("📊 City Comparison Overview")

    available_aqi = df.dropna(subset=["US AQI"]).copy()

    if not available_aqi.empty:
        best_city = available_aqi.loc[
            available_aqi["US AQI"].idxmin()
        ]

        highest_city = available_aqi.loc[
            available_aqi["US AQI"].idxmax()
        ]

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Cities Compared",
                len(records)
            )

        with col2:
            st.metric(
                "Lowest US AQI",
                f"{best_city['US AQI']:.0f}",
                best_city["City"]
            )

        with col3:
            st.metric(
                "Highest US AQI",
                f"{highest_city['US AQI']:.0f}",
                highest_city["City"]
            )

    else:
        st.warning("US AQI readings are unavailable for the selected cities.")

    st.divider()

    st.subheader("🌫️ US AQI Comparison")

    if not available_aqi.empty:
        aqi_chart = available_aqi[
            ["City", "US AQI"]
        ].set_index("City")

        st.bar_chart(
            aqi_chart,
            y="US AQI",
            height=400
        )

    else:
        st.warning("No AQI values available for charting.")

    st.divider()

    st.subheader("🫁 PM2.5 Comparison")

    available_pm = df.dropna(subset=["PM2.5"])

    if not available_pm.empty:
        pm_chart = available_pm[
            ["City", "PM2.5"]
        ].set_index("City")

        st.bar_chart(
            pm_chart,
            y="PM2.5",
            height=350
        )
    else:
        st.warning("No PM2.5 values available.")

    st.divider()

    st.subheader("📋 Detailed City Comparison")

    display_columns = [
        "City",
        "US AQI",
        "AQI Category",
        "PM2.5",
        "PM10",
        "NO2",
        "SO2",
        "Ozone",
        "Model Time"
    ]

    display_df = df[display_columns].copy()

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    csv_data = display_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇️ Download City Comparison CSV",
        data=csv_data,
        file_name="airwatch_city_comparison.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.divider()

    st.subheader("How to Interpret the Comparison")

    st.write(
        "- Lower US AQI indicates better air quality under the US AQI scale."
    )
    st.write(
        "- Higher PM2.5 indicates a greater concentration of fine particles."
    )
    st.write(
        "- The city with the lowest AQI is not necessarily the safest "
        "in every health-related respect."
    )

    st.caption(
        "Data comes from approximate city-level atmospheric model grid cells. "
        "Different cities may have different model timestamps."
    )

except Exception as error:
    st.error(f"City comparison failed: {error}")
    st.exception(error)
