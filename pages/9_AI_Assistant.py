
import os
import re
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.area_air_quality import get_bengaluru_area_readings
from src.predictor import predict_city


# ---------------------------------------------------------
# 1. APPLICATION CONFIGURATION
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

st.set_page_config(
    page_title="AirWatch AI Assistant",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AirWatch AI Assistant")
st.caption("Live AQI comparison, predictions and health guidance")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("AIRWATCH_GEMINI_MODEL", "gemini-helium")


# ---------------------------------------------------------
# 2. CITY DATABASE
# ---------------------------------------------------------

CITY_COORDINATES = {
    "Bengaluru": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
}

CITY_ALIASES = {
    "Bangalore": "Bengaluru",
    "Bengaluru": "Bengaluru",
    "Delhi": "Delhi",
    "New Delhi": "Delhi",
    "Mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Chennai": "Chennai",
    "Madras": "Chennai",
    "Hyderabad": "Hyderabad",
    "Kolkata": "Kolkata",
    "Calcutta": "Kolkata",
    "Pune": "Pune",
}


# ---------------------------------------------------------
# 3. GEMINI CLIENT
# ---------------------------------------------------------

@st.cache_resource
def get_gemini_client(api_key, model):
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )


# ---------------------------------------------------------
# 4. CITY DETECTION
# ---------------------------------------------------------

def detect_cities(question):

    found = []

    for alias, city in CITY_ALIASES.items():

        pattern = r"\b" + re.escape(alias) + r"\b"

        if re.search(pattern, question, re.IGNORECASE):

            if city not in found:
                found.append(city)

    comparison_phrases = [
        "which city",
        "more hazardous",
        "most polluted",
        "worst air quality",
        "compare cities",
        "which is more polluted",
        "which city is worse"
    ]

    if not found and any(
        phrase in question.lower()
        for phrase in comparison_phrases
    ):
        found = list(CITY_COORDINATES.keys())

    return found


# ---------------------------------------------------------
# 5. LIVE AQI RETRIEVAL
# ---------------------------------------------------------

@st.cache_data(ttl=900)
def get_city_live_aqi(city):

    if city not in CITY_COORDINATES:
        return {
            "city": city,
            "error": "City not supported"
        }

    latitude, longitude = CITY_COORDINATES[city]

    url = "https://air-quality-api.open-meteo.com/v1/air-quality"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "us_aqi,pm2_5,pm10",
        "timezone": "Asia/Kolkata"
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()
    current = data.get("current", {})

    aqi = current.get("us_aqi")

    if aqi is None:
        return {
            "city": city,
            "error": "Live AQI unavailable"
        }

    return {
        "city": city,
        "aqi": float(aqi),
        "pm25": current.get("pm2_5"),
        "pm10": current.get("pm10"),
        "time": current.get("time"),
        "latitude": latitude,
        "longitude": longitude
    }


# ---------------------------------------------------------
# 6. AQI CATEGORY
# ---------------------------------------------------------

def get_category(aqi):

    if aqi <= 50:
        return "Good"

    elif aqi <= 100:
        return "Moderate"

    elif aqi <= 150:
        return "Unhealthy for sensitive groups"

    elif aqi <= 200:
        return "Unhealthy"

    elif aqi <= 300:
        return "Very unhealthy"

    else:
        return "Hazardous"


# ---------------------------------------------------------
# 7. MULTI-CITY COMPARISON
# ---------------------------------------------------------

def get_city_comparison(cities):

    results = []
    errors = []

    for city in cities:

        try:

            result = get_city_live_aqi(city)

            if "error" in result:
                errors.append(
                    f"{city}: {result['error']}"
                )
                continue

            result["category"] = get_category(
                result["aqi"]
            )

            results.append(result)

        except Exception as error:

            errors.append(
                f"{city}: {str(error)[:200]}"
            )

    results.sort(
        key=lambda item: item["aqi"],
        reverse=True
    )

    return results, errors


# ---------------------------------------------------------
# 8. HISTORICAL AND PROJECT INFORMATION
# ---------------------------------------------------------

def get_project_context(question):

    q = question.lower()
    context = []

    # Live city AQI
    cities = detect_cities(question)

    if cities:

        results, errors = get_city_comparison(cities)

        if results:

            comparison = pd.DataFrame(results)

            context.append(
                "LIVE CITY AQI COMPARISON "
                "(Open-Meteo US AQI estimates):\n"
                + comparison.to_string(index=False)
            )

            context.append(
                f"Highest retrieved AQI: "
                f"{results[0]['city']} "
                f"({results[0]['aqi']:.0f})."
            )

        if errors:
            context.append(
                "Unavailable cities: " + str(errors)
            )

    # Bengaluru area readings
    area_keywords = [
        "area",
        "neighbourhood",
        "neighborhood",
        "whitefield",
        "hebbal",
        "indiranagar",
        "koramangala",
        "electronic city"
    ]

    if any(word in q for word in area_keywords):

        try:

            areas, errors = get_bengaluru_area_readings()

            if areas is not None and not areas.empty:

                context.append(
                    "BENGALURU AREA AQI ESTIMATES:\n"
                    + areas.to_string(index=False)
                )

            if errors:
                context.append(
                    "Area retrieval warnings: " + str(errors)
                )

        except Exception as error:

            context.append(
                "Area retrieval failed: " + str(error)
            )

    # Historical prediction
    if any(word in q for word in [
        "predict",
        "prediction",
        "forecast",
        "tomorrow"
    ]):

        try:

            prediction = predict_city("Bengaluru")

            context.append(
                "HISTORICAL MODEL PREDICTION:\n"
                + str(prediction)
                + "\nDataset ends on 2020-07-01. "
                "This is not a current forecast."
            )

        except Exception as error:

            context.append(
                "Prediction retrieval failed: " + str(error)
            )

    # Historical data
    if any(word in q for word in [
        "historical",
        "history",
        "dataset",
        "trend",
        "2019",
        "2020"
    ]):

        try:

            data = pd.read_csv(
                ROOT / "data" / "city_day.csv"
            )

            summary = (
                data.groupby("City")["AQI"]
                .agg(["mean", "min", "max", "count"])
                .round(2)
                .sort_values(
                    "mean",
                    ascending=False
                )
            )

            context.append(
                "HISTORICAL CITY AQI SUMMARY:\n"
                + summary.to_string()
                + "\nHistorical dataset ends on 2020-07-01."
            )

        except Exception as error:

            context.append(
                "Historical data retrieval failed: " + str(error)
            )

    return "\n\n".join(context)


# ---------------------------------------------------------
# 9. DIRECT AQI ANSWER WITHOUT GEMINI
# ---------------------------------------------------------

def build_direct_answer(question, context):

    cities = detect_cities(question)

    if not cities:
        return None

    results, errors = get_city_comparison(cities)

    if not results:
        return (
            "I could not retrieve live AQI readings for the requested "
            "cities. Please try again later.\n\n"
            + "\n".join(errors)
        )

    lines = [
        "## 🌍 Live City AQI Comparison",
        "",
        "| City | US AQI | Category | PM2.5 | PM10 |",
        "|---|---:|---|---:|---:|"
    ]

    for item in results:

        pm25 = item["pm25"]
        pm10 = item["pm10"]

        lines.append(
            f"| {item['city']} "
            f"| {item['aqi']:.0f} "
            f"| {item['category']} "
            f"| {pm25 if pm25 is not None else 'N/A'} "
            f"| {pm10 if pm10 is not None else 'N/A'} |"
        )

    highest = results[0]

    lines.extend([
        "",
        "### Result",
        "",
        f"**{highest['city']} has the highest retrieved AQI "
        f"({highest['aqi']:.0f})**, making it the more polluted "
        "city among the available readings.",
        "",
        f"Reading time: {highest['time']}",
        "",
        "AQI values are Open-Meteo model-based US AQI estimates, "
        "not direct CPCB monitoring-station measurements."
    ])

    if errors:
        lines.extend([
            "",
            "### Cities unavailable",
            "",
            *[f"- {error}" for error in errors]
        ])

    return "\n".join(lines)


# ---------------------------------------------------------
# 10. GEMINI RESPONSE
# ---------------------------------------------------------

def generate_ai_answer(question, context):

    client = get_gemini_client(API_KEY, MODEL)

    prompt = f"""
You are AirWatch AI, an air-quality monitoring assistant.

Answer the user's question using the supplied project data.

Rules:
- Never invent AQI readings.
- Compare only cities with retrieved live readings.
- Higher US AQI indicates more polluted air in this comparison.
- Clearly distinguish live readings from historical information.
- Historical dataset ends on 2020-07-01.
- Historical predictions are not current forecasts.
- Health advice is general information, not medical diagnosis.
- Identify unavailable data honestly.

AIRWATCH DATA:

{context}

USER QUESTION:

{question}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text or "Gemini returned an empty response."


# ---------------------------------------------------------
# 11. CHAT INTERFACE
# ---------------------------------------------------------

if "airwatch_messages" not in st.session_state:

    st.session_state.airwatch_messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I am your AirWatch AI Assistant. "
                "Ask me about live AQI, compare Indian cities, "
                "Bengaluru neighbourhoods, historical trends "
                "or health precautions."
            )
        }
    ]


for message in st.session_state.airwatch_messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


question = st.chat_input(
    "Ask AirWatch about air quality..."
)


if question:

    st.session_state.airwatch_messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "Retrieving AQI information..."
        ):

            context = ""

            try:
                context = get_project_context(question)

            except Exception as error:
                context = (
                    "Project information retrieval error: "
                    + str(error)
                )

            # Try Gemini first
            answer = None

            if API_KEY:

                try:

                    with st.spinner(
                        "Generating AI explanation..."
                    ):

                        answer = generate_ai_answer(
                            question,
                            context
                        )

                except Exception as error:

                    error_text = str(error)

                    if "503" in error_text or "UNAVAILABLE" in error_text:

                        st.warning(
                            "Gemini is temporarily overloaded. "
                            "AirWatch is using its direct AQI analysis."
                        )

                    else:

                        st.warning(
                            "Gemini could not generate a response. "
                            "AirWatch is using its direct analysis."
                        )

            # Direct comparison fallback
            if not answer:

                direct_answer = build_direct_answer(
                    question,
                    context
                )

                if direct_answer:

                    answer = direct_answer

                elif context:

                    answer = (
                        "## AirWatch Project Information\n\n"
                        + context
                        + "\n\nGemini AI is temporarily unavailable. "
                        "The retrieved project information is shown above."
                    )

                else:

                    answer = (
                        "I could not retrieve the required AQI information. "
                        "Please try again later."
                    )

        st.markdown(answer)

    st.session_state.airwatch_messages.append(
        {
            "role": "assistant",
            "content": answer
        }
    )


# ---------------------------------------------------------
# 12. CLEAR CHAT
# ---------------------------------------------------------

if st.button("🗑️ Clear conversation"):

    st.session_state.airwatch_messages = []

    st.rerun()
