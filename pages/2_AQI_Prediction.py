
import streamlit as st
import pandas as pd

from src.predictor import predict_city, get_available_cities
from src.ui_theme import apply_theme

st.set_page_config(
    page_title="AQI Prediction | AirWatch",
    page_icon="🔮",
    layout="wide"
)

apply_theme()

st.title("🔮 AQI Prediction")
st.caption("AI-powered next-day Air Quality Index prediction")

st.info(
    "Historical ML demonstration: predictions use the Kaggle dataset "
    "covering 2015–2020. They are not current live AQI readings."
)

try:
    cities = get_available_cities()

    if not cities:
        st.error("No cities are available in the dataset.")
        st.stop()

    default_city = "Bengaluru" if "Bengaluru" in cities else cities[0]

    selected_city = st.selectbox(
        "Select a city",
        cities,
        index=cities.index(default_city)
    )

    if st.button("Predict Next-Day AQI", type="primary", use_container_width=True):
        with st.spinner("Running the Random Forest prediction model..."):
            result = predict_city(selected_city)
            st.session_state["aqi_prediction_result"] = result

    result = st.session_state.get("aqi_prediction_result")

    if result:
        st.divider()

        st.subheader(f"Prediction for {result['city']}")

        st.caption(
            f"Latest historical record: {result['source_date']} | "
            f"Predicted date: {result['prediction_date']}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Latest Historical AQI",
                f"{result['latest_aqi']:.0f}"
            )

        with col2:
            st.metric(
                "Predicted Next-Day AQI",
                f"{result['predicted_aqi']:.1f}",
                delta=f"{result['predicted_aqi'] - result['latest_aqi']:+.1f}"
            )

        with col3:
            st.metric(
                "Predicted Category",
                result["category"]
            )

        st.divider()

        st.subheader("AQI Prediction Analysis")

        aqi_value = max(0, min(500, int(round(result["predicted_aqi"]))))
        st.progress(aqi_value / 500)

        st.caption(f"Predicted AQI scale: {aqi_value} / 500")

        chart_data = pd.DataFrame({
            "Measurement": ["Latest historical AQI", "Predicted next-day AQI"],
            "AQI": [
                result["latest_aqi"],
                result["predicted_aqi"]
            ]
        }).set_index("Measurement")

        st.bar_chart(chart_data)

        st.divider()

        st.subheader("Model Information")

        info_col1, info_col2 = st.columns(2)

        with info_col1:
            st.write("**Machine Learning Algorithm**")
            st.write(result["model"])

            st.write("**Model MAE**")
            st.write(f"{result['model_mae']:.2f} AQI points")

        with info_col2:
            st.write("**Prediction Target**")
            st.write("Same city's AQI on the following calendar day")

            st.write("**Prediction Date**")
            st.write(result["prediction_date"])

        st.warning(result["data_warning"])

        st.caption(
            "The model's historical test MAE is an evaluation metric, "
            "not a guarantee of prediction accuracy."
        )

    else:
        st.info(
            "Select a city and click 'Predict Next-Day AQI' "
            "to generate your first prediction."
        )

except Exception as error:
    st.error(f"Unable to load AQI prediction: {error}")
    st.exception(error)
