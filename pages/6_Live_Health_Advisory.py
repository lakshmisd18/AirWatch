
import streamlit as st

from src.live_air_quality import (
    get_live_air_quality,
    get_us_aqi_category
)
from src.predictor import get_available_cities
from src.ui_theme import apply_theme

st.set_page_config(
    page_title="Live Health Advisory | AirWatch",
    page_icon="🏥",
    layout="wide"
)

apply_theme()

st.title("🏥 Live AQI Health Advisory")
st.caption("Health precautions based on current model-based US AQI")

st.info(
    "This page provides general public-health guidance based on the "
    "US AQI scale. It is not a medical diagnosis or a substitute for "
    "official health advice."
)


def get_advisory(aqi):
    if aqi <= 50:
        return {
            "level": "Good",
            "color": "success",
            "general": [
                "Enjoy normal outdoor activities.",
                "Continue your usual outdoor exercise."
            ],
            "sensitive": [
                "No special precautions are generally needed."
            ]
        }

    elif aqi <= 100:
        return {
            "level": "Moderate",
            "color": "success",
            "general": [
                "Most people can continue normal outdoor activities.",
                "Consider reducing prolonged, intense outdoor exercise if you experience symptoms."
            ],
            "sensitive": [
                "Unusually sensitive people may experience symptoms.",
                "People with asthma or other respiratory conditions should follow their existing care plan."
            ]
        }

    elif aqi <= 150:
        return {
            "level": "Unhealthy for Sensitive Groups",
            "color": "warning",
            "general": [
                "Most people can continue normal activities.",
                "Consider reducing prolonged or intense outdoor exertion if symptoms occur."
            ],
            "sensitive": [
                "Children, older adults, and people with heart or lung conditions should reduce prolonged or intense outdoor activity.",
                "Keep prescribed medication and follow your clinician's advice."
            ]
        }

    elif aqi <= 200:
        return {
            "level": "Unhealthy",
            "color": "warning",
            "general": [
                "Reduce prolonged or intense outdoor physical activity.",
                "Consider moving exercise indoors or rescheduling it."
            ],
            "sensitive": [
                "Children, older adults, and people with heart or lung conditions should avoid prolonged or intense outdoor activity.",
                "Keep windows closed when outdoor air is polluted, if indoor air is cleaner."
            ]
        }

    elif aqi <= 300:
        return {
            "level": "Very Unhealthy",
            "color": "error",
            "general": [
                "Avoid outdoor physical exertion.",
                "Reduce time spent outdoors and choose cleaner indoor spaces."
            ],
            "sensitive": [
                "Children, older adults, and people with heart or lung conditions should remain indoors in cleaner air.",
                "Use a well-fitted particulate respirator outdoors if going outside is unavoidable."
            ]
        }

    return {
        "level": "Hazardous",
        "color": "error",
        "general": [
            "Avoid outdoor activities.",
            "Stay indoors in cleaner air and follow local public-health instructions."
        ],
        "sensitive": [
            "Children, older adults, and people with heart or lung conditions should avoid outdoor exposure.",
            "If evacuation or other official instructions are issued, follow them."
        ]
    }


try:
    cities = get_available_cities()

    default_city = (
        "Bengaluru" if "Bengaluru" in cities else cities[0]
    )

    selected_city = st.selectbox(
        "Select your city",
        cities,
        index=cities.index(default_city)
    )

    if st.button(
        "Generate Health Advisory",
        type="primary",
        use_container_width=True
    ):
        get_live_air_quality.clear()

        with st.spinner("Checking current air-quality conditions..."):
            result = get_live_air_quality(selected_city)

        st.session_state["health_advisory_result"] = result
        st.session_state["health_advisory_city"] = selected_city

    result = st.session_state.get("health_advisory_result")
    result_city = st.session_state.get("health_advisory_city")

    if result and result_city == selected_city:
        current = result["current"]
        location = result["location"]

        aqi = current.get("us_aqi")

        st.divider()

        st.subheader(f"Health Advisory for {location['name']}")

        st.caption(
            f"Model timestamp: {current.get('time', 'Unavailable')}"
        )

        if aqi is None:
            st.warning(
                "The API did not return a US AQI value. "
                "A health advisory cannot be generated."
            )
            st.stop()

        advisory = get_advisory(float(aqi))

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Current US AQI", round(aqi))

        with col2:
            st.metric("Air Quality Category", advisory["level"])

        if advisory["color"] == "success":
            st.success(f"Air quality category: {advisory['level']}")
        elif advisory["color"] == "warning":
            st.warning(f"Air quality category: {advisory['level']}")
        else:
            st.error(f"Air quality category: {advisory['level']}")

        st.divider()

        st.subheader("👥 General Public Recommendations")

        for recommendation in advisory["general"]:
            st.markdown(f"- {recommendation}")

        st.divider()

        st.subheader("🫁 Sensitive Groups Recommendations")

        for recommendation in advisory["sensitive"]:
            st.markdown(f"- {recommendation}")

        st.divider()

        st.subheader("🌿 Additional Precautions")

        precautions = [
            "Check local air-quality updates before outdoor activities.",
            "Avoid heavy outdoor exercise when air pollution is high.",
            "Keep indoor spaces clean and reduce sources of indoor smoke.",
            "Follow official local health advisories.",
            "Seek medical help if you experience severe breathing difficulty or chest pain."
        ]

        for item in precautions:
            st.markdown(f"- {item}")

        st.divider()

        st.subheader("Pollutant Information")

        units = result["units"]

        pollutants = [
            ("PM2.5", "pm2_5"),
            ("PM10", "pm10"),
            ("Nitrogen Dioxide", "nitrogen_dioxide"),
            ("Sulphur Dioxide", "sulphur_dioxide"),
            ("Ozone", "ozone")
        ]

        cols = st.columns(3)

        for index, (label, key) in enumerate(pollutants):
            value = current.get(key)
            unit = units.get(key, "")

            with cols[index % 3]:
                if value is not None:
                    st.metric(label, f"{value:.2f} {unit}")
                else:
                    st.metric(label, "Unavailable")

        st.caption(
            "AQI categories and recommendations use the US AQI framework. "
            "They are general guidance, not CPCB-specific medical advice. "
            "Individual health risks vary."
        )

    else:
        st.info(
            "Choose a city and click Generate Health Advisory "
            "to view current health recommendations."
        )

except Exception as error:
    st.error(f"Unable to generate health advisory: {error}")
    st.exception(error)
