
import streamlit as st
import pandas as pd
import pydeck as pdk

from src.area_air_quality import get_bengaluru_area_readings, BENGALURU_AREAS

st.set_page_config(
    page_title="Bengaluru Area AQI Heatmap",
    page_icon="🗺️",
    layout="wide"
)

st.title("🗺️ Bengaluru Area-wise AQI Heatmap")
st.caption("Live neighbourhood-level air quality estimates")

st.info(
    "Readings use Open-Meteo's model-based estimates and US AQI. "
    "They are not direct CPCB monitoring-station measurements."
)

# Select neighbourhoods
areas = list(BENGALURU_AREAS.keys())

selected_areas = st.multiselect(
    "Select Bengaluru neighbourhoods",
    options=areas,
    default=areas
)

col1, col2 = st.columns([1, 4])

with col1:
    refresh = st.button("🔄 Refresh AQI", type="primary")

if refresh:
    st.cache_data.clear()
    st.rerun()

if not selected_areas:
    st.warning("Please select at least one neighbourhood.")
    st.stop()

# Retrieve AQI readings
with st.spinner("Retrieving Bengaluru area-wise AQI readings..."):
    try:
        df, errors = get_bengaluru_area_readings(selected_areas)
    except Exception as error:
        st.error(f"Unable to retrieve AQI readings: {error}")
        st.stop()

if df is None or df.empty:
    st.error("No AQI readings were returned.")
    if errors:
        st.write(errors)
    st.stop()

# Convert actual returned column names into standard names
df = df.rename(columns={
    "Area": "area",
    "Latitude": "latitude",
    "Longitude": "longitude",
    "US AQI": "aqi",
    "Category": "category",
    "PM2.5": "pm25",
    "PM10": "pm10",
    "CO": "co",
    "NO2": "no2",
    "SO2": "so2",
    "Ozone": "ozone",
    "Reading Time": "reading_time",
    "Color": "source_color"
})

required_columns = ["area", "latitude", "longitude", "aqi"]

missing = [
    column for column in required_columns
    if column not in df.columns
]

if missing:
    st.error(f"Required columns are missing: {missing}")
    st.write("Columns received:", list(df.columns))
    st.stop()

# Clean numeric fields
for column in [
    "latitude", "longitude", "aqi",
    "pm25", "pm10", "co", "no2", "so2", "ozone"
]:
    if column in df.columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

df = df.dropna(subset=["latitude", "longitude", "aqi"])

if df.empty:
    st.warning("No valid AQI readings are available for the map.")
    st.stop()

# AQI colour classification (US AQI)
def get_map_color(aqi):
    if aqi <= 50:
        return [0, 180, 80, 200]
    elif aqi <= 100:
        return [255, 220, 0, 200]
    elif aqi <= 150:
        return [255, 140, 0, 200]
    elif aqi <= 200:
        return [230, 40, 40, 200]
    elif aqi <= 300:
        return [150, 50, 180, 200]
    else:
        return [120, 20, 40, 200]

df["map_color"] = df["aqi"].apply(get_map_color)

# Summary metrics
st.subheader("Air Quality Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Areas monitored", len(df))
c2.metric("Highest AQI", f"{df['aqi'].max():.0f}")
c3.metric("Lowest AQI", f"{df['aqi'].min():.0f}")
c4.metric("Average AQI", f"{df['aqi'].mean():.1f}")

# Map
st.subheader("📍 Bengaluru Neighbourhood AQI Map")

map_layer = pdk.Layer(
    "ScatterplotLayer",
    data=df,
    get_position="[longitude, latitude]",
    get_fill_color="map_color",
    get_radius=650,
    radius_min_pixels=8,
    radius_max_pixels=30,
    pickable=True,
    auto_highlight=True,
)

view_state = pdk.ViewState(
    latitude=12.9716,
    longitude=77.5946,
    zoom=10,
    pitch=0,
)

tooltip = {
    "html": """
        <b>{area}</b><br/>
        US AQI: {aqi}<br/>
        Category: {category}<br/>
        PM2.5: {pm25}<br/>
        PM10: {pm10}
    """,
    "style": {
        "backgroundColor": "#10243a",
        "color": "white"
    }
}

deck = pdk.Deck(
    layers=[map_layer],
    initial_view_state=view_state,
    tooltip=tooltip,
    map_style=None,
)

st.pydeck_chart(deck, width="stretch")

# AQI legend
st.markdown("### AQI Colour Legend")

legend = st.columns(6)

legend_items = [
    ("🟢", "Good", "0–50"),
    ("🟡", "Moderate", "51–100"),
    ("🟠", "Unhealthy for sensitive groups", "101–150"),
    ("🔴", "Unhealthy", "151–200"),
    ("🟣", "Very unhealthy", "201–300"),
    ("🟤", "Hazardous", "301+"),
]

for column, item in zip(legend, legend_items):
    with column:
        st.markdown(f"**{item[0]} {item[1]}**")
        st.caption(item[2])

# Area comparison
st.subheader("📊 Neighbourhood AQI Comparison")

chart_data = df[["area", "aqi"]].set_index("area")
st.bar_chart(chart_data)

# Pollutant comparison
if "pm25" in df.columns and "pm10" in df.columns:
    st.subheader("Pollutant Comparison")

    pollutant_data = df.set_index("area")[["pm25", "pm10"]]
    st.bar_chart(pollutant_data)

# Detailed table
st.subheader("📋 Detailed Area-wise AQI Readings")

display_columns = [
    "area", "aqi", "category",
    "pm25", "pm10", "co", "no2",
    "so2", "ozone", "reading_time"
]

display_columns = [
    column for column in display_columns
    if column in df.columns
]

display_df = df[display_columns].copy()

display_df = display_df.rename(columns={
    "area": "Area",
    "aqi": "US AQI",
    "category": "Category",
    "pm25": "PM2.5",
    "pm10": "PM10",
    "co": "CO",
    "no2": "NO2",
    "so2": "SO2",
    "ozone": "Ozone",
    "reading_time": "Reading Time"
})

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)

# Download report
csv_data = display_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download Area AQI Report",
    data=csv_data,
    file_name="AirWatch_Bengaluru_Area_AQI.csv",
    mime="text/csv"
)

# Retrieval errors
if errors:
    st.warning("Some neighbourhood readings could not be retrieved.")
    st.write(errors)

st.divider()

st.caption(
    "AirWatch uses Open-Meteo model-based estimates. "
    "Values may be similar across nearby areas because of the underlying "
    "model's spatial resolution. They are not individual ground-station readings."
)
