
from src.ui_theme import apply_theme
apply_theme()
import streamlit as st
from src.health_advisor import get_advisory
from src.aqi_calculator import aqi_category

st.set_page_config(page_title="Health Advisory", page_icon="🩺", layout="wide")
st.title("🩺 Health Advisory")
aqi = st.number_input("Enter AQI value", min_value=0, max_value=500, value=100, step=1)
profile = st.selectbox("Select population profile", [
    "General Public", "Children", "Elderly",
    "Asthma / Respiratory Patients", "Outdoor Workers / Athletes"
])
result = get_advisory(aqi, profile)
st.metric("AQI category", result["category"])
st.subheader("General recommendation")
st.write(result["general_advice"])
st.subheader(f"Advice for: {profile}")
st.write(result["profile_advice"])
st.caption(result["disclaimer"])
