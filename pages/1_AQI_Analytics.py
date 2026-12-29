
from src.ui_theme import apply_theme
apply_theme()
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "city_day.csv"
st.set_page_config(page_title="AQI Analytics", page_icon="📊", layout="wide")
st.title("📊 AQI Analytics")
if not DATA.exists():
    st.error("Missing data/city_day.csv"); st.stop()
df = pd.read_csv(DATA)
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")
df = df.dropna(subset=["City", "Date", "AQI"])
if df.empty:
    st.warning("No usable data."); st.stop()
cities = sorted(df["City"].unique())
chosen = st.multiselect("Choose cities", cities, default=cities[:min(4, len(cities))])
if not chosen:
    st.info("Select at least one city."); st.stop()
data = df[df["City"].isin(chosen)]
min_date, max_date = data["Date"].min().date(), data["Date"].max().date()
date_range = st.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
if isinstance(date_range, tuple) and len(date_range) == 2:
    data = data[(data["Date"].dt.date >= date_range[0]) & (data["Date"].dt.date <= date_range[1])]
a, b, c = st.columns(3)
a.metric("Average AQI", f"{data['AQI'].mean():.1f}" if not data.empty else "—")
b.metric("Maximum AQI", f"{data['AQI'].max():.0f}" if not data.empty else "—")
c.metric("Records", f"{len(data):,}")
if not data.empty:
    st.plotly_chart(px.line(data.sort_values("Date"), x="Date", y="AQI", color="City", title="AQI trend by city"), width="stretch")
    st.plotly_chart(px.box(data, x="City", y="AQI", title="AQI distribution by city"), width="stretch")
    st.dataframe(data.sort_values("Date", ascending=False), width="stretch")
    st.download_button("Download filtered analytics CSV", data.to_csv(index=False).encode(), "airwatch_analytics.csv", "text/csv")
