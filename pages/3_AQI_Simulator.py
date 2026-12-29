
from src.ui_theme import apply_theme
apply_theme()
import streamlit as st
import plotly.express as px
import pandas as pd
from src.aqi_calculator import aqi_category
from src.health_advisor import get_advisory

st.set_page_config(page_title="AQI Simulator", page_icon="🧪", layout="wide")
st.title("🧪 AQI Scenario Simulator")
st.caption("Explore hypothetical AQI values. This is a learning simulator, not an official pollutant-to-AQI calculator.")
aqi = st.slider("Choose a hypothetical AQI", 0, 500, 100)
category = aqi_category(aqi)
st.metric("Simulated AQI", aqi, category)
advice = get_advisory(aqi)
st.subheader("What this level means")
st.write(advice["general_advice"])
st.write(advice["profile_advice"])
st.caption(advice["disclaimer"])
chart = pd.DataFrame({"AQI level": [0, 50, 100, 200, 300, 400, 500], "Reference": [0, 50, 100, 200, 300, 400, 500]})
st.plotly_chart(px.line(chart, x="AQI level", y="Reference", title="AQI scale reference"), width="stretch")
