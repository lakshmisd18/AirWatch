
from src.ui_theme import apply_theme
apply_theme()
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "city_day.csv"
st.set_page_config(page_title="City Comparison", page_icon="🏙️", layout="wide")
st.title("🏙️ City Comparison")
if not DATA.exists():
    st.error("Missing data/city_day.csv"); st.stop()
df = pd.read_csv(DATA)
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["AQI"] = pd.to_numeric(df["AQI"], errors="coerce")
df = df.dropna(subset=["City", "Date", "AQI"])
cities = sorted(df["City"].unique())
selected = st.multiselect("Select cities to compare", cities, default=cities[:min(5, len(cities))])
if not selected:
    st.info("Select at least one city."); st.stop()
data = df[df["City"].isin(selected)]
summary = data.groupby("City")["AQI"].agg(["mean", "max", "min", "count"]).reset_index()
summary.columns = ["City", "Average AQI", "Maximum AQI", "Minimum AQI", "Records"]
st.subheader("City summary")
st.dataframe(summary.round(1), width="stretch", hide_index=True)
st.plotly_chart(px.bar(summary, x="City", y="Average AQI", color="Average AQI", title="Average AQI comparison"), width="stretch")
st.plotly_chart(px.line(data.sort_values("Date"), x="Date", y="AQI", color="City", title="Historical AQI trends"), width="stretch")
