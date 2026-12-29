
from src.ui_theme import apply_theme
apply_theme()
from pathlib import Path
import sys
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.aqi_calculator import aqi_category, category_color
from src.health_advisor import get_advisory

DATA = ROOT / "data" / "city_day.csv"
st.set_page_config(page_title="AirWatch | AQI Monitoring", page_icon="🌍", layout="wide")

st.title("🌍 AirWatch")
st.caption("Smart Air Quality Monitoring, Historical Analysis, Prediction & Health Advisory")
st.warning("Historical dataset notice: the Kaggle city_day.csv data ends in 2020. It is not a live AQI feed. Forecasts are model estimates based on historical observations.")

if not DATA.exists():
    st.error("Dataset not found. Place city_day.csv inside the data folder.")
    st.stop()

df = pd.read_csv(DATA)
required = {"City", "Date", "AQI"}
if not required.issubset(df.columns):
    st.error("city_day.csv must contain City, Date and AQI columns.")
    st.stop()
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")
df = df.dropna(subset=["City", "Date", "AQI"])
if df.empty:
    st.error("No valid records found in the dataset.")
    st.stop()

cities = sorted(df["City"].dropna().unique())
selected_city = st.selectbox("Select city", cities)
city_df = df[df["City"] == selected_city].sort_values("Date")
latest = city_df.iloc[-1]
aqi = float(latest["AQI"])
category = aqi_category(aqi)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Latest recorded AQI", f"{aqi:.0f}")
c2.metric("AQI category", category)
c3.metric("Record date", latest["Date"].strftime("%d %b %Y"))
c4.metric("Available records", f"{len(city_df):,}")

st.subheader(f"{selected_city} — historical AQI trend")
fig = px.line(city_df, x="Date", y="AQI", title="Recorded AQI over time")
fig.update_layout(xaxis_title="Date", yaxis_title="AQI", hovermode="x unified")
st.plotly_chart(fig, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Latest available pollutant readings")
    pollutant_cols = [c for c in ["PM2.5","PM10","NO","NO2","NOx","NH3","CO","SO2","O3","Benzene","Toluene","Xylene"] if c in city_df.columns]
    if pollutant_cols:
        vals = pd.DataFrame({"Pollutant": pollutant_cols, "Value": [pd.to_numeric(pd.Series([latest.get(c)]), errors="coerce").iloc[0] for c in pollutant_cols]})
        vals = vals.dropna()
        if not vals.empty:
            st.plotly_chart(px.bar(vals, x="Pollutant", y="Value", title="Latest pollutant values"), width="stretch")
        else:
            st.info("No pollutant values are available for the latest row.")
    else:
        st.info("Pollutant columns are not present.")
with right:
    st.subheader("Health advisory")
    advisory = get_advisory(aqi)
    st.markdown(f"**{advisory['category']}**")
    st.write(advisory["general_advice"])
    st.caption(advisory["disclaimer"])

st.subheader("Dataset overview")
st.write(f"Date coverage: **{city_df['Date'].min():%d %b %Y}** to **{city_df['Date'].max():%d %b %Y}**")
st.write(f"Cities in dataset: **{len(cities)}**")
st.download_button("Download selected city data (CSV)", city_df.to_csv(index=False).encode("utf-8"), file_name=f"{selected_city}_historical_aqi.csv", mime="text/csv")
