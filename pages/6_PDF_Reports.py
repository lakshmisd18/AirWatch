
import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)

from src.live_air_quality import get_live_air_quality
from src.predictor import predict_city
from src.ui_theme import apply_theme

apply_theme()

st.set_page_config(
    page_title="AirWatch - PDF Reports",
    page_icon="📄",
    layout="wide"
)

st.title("📄 AirWatch PDF Reports")
st.write("Generate and download a city-wise air quality report.")

st.info(
    "This report combines live model-based US AQI readings from Open-Meteo "
    "with predictions from your historical machine learning model."
)

# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_category(aqi):
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi <= 200:
        return "Unhealthy"
    elif aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def make_pdf(city, live_data, prediction):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=23,
        textColor=colors.HexColor("#087E8B"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#087E8B"),
        spaceBefore=14,
        spaceAfter=8
    )

    normal_style = styles["BodyText"]

    story = []

    current = live_data.get("current", {})
    location = live_data.get("location", {})

    current_aqi = current.get("us_aqi", "Unavailable")

    story.append(Paragraph("AIRWATCH", title_style))
    story.append(
        Paragraph(
            "Smart Air Quality Monitoring & Prediction Report",
            ParagraphStyle(
                "Subtitle",
                parent=normal_style,
                alignment=TA_CENTER,
                fontSize=11
            )
        )
    )

    story.append(Spacer(1, 12))

    story.append(Paragraph("Report Information", heading_style))

    report_info = [
        ["City", str(city)],
        ["Location", str(location.get("name", city))],
        ["Generated on", datetime.now().strftime("%d-%m-%Y %I:%M %p")],
        ["Live AQI source", "Open-Meteo Air Quality API"],
        ["AQI standard", "US AQI"]
    ]

    info_table = Table(report_info, colWidths=[150, 340])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#DCEFF0")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))
    story.append(info_table)

    story.append(Paragraph("Live Air Quality", heading_style))

    category = (
        get_category(float(current_aqi))
        if current_aqi != "Unavailable"
        else "Unavailable"
    )

    live_rows = [
        ["Measurement", "Current Reading"],
        ["US AQI", str(current_aqi)],
        ["AQI Category", category],
        ["PM2.5", str(current.get("pm2_5", "N/A"))],
        ["PM10", str(current.get("pm10", "N/A"))],
        ["Carbon Monoxide", str(current.get("carbon_monoxide", "N/A"))],
        ["Nitrogen Dioxide", str(current.get("nitrogen_dioxide", "N/A"))],
        ["Sulphur Dioxide", str(current.get("sulphur_dioxide", "N/A"))],
        ["Ozone", str(current.get("ozone", "N/A"))]
    ]

    live_table = Table(live_rows, colWidths=[220, 270])
    live_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#087E8B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))
    story.append(live_table)

    story.append(Paragraph("Machine Learning Prediction", heading_style))

    if prediction:
        prediction_rows = [
            ["Prediction Detail", "Value"],
            ["Latest historical AQI", str(prediction.get("latest_aqi", "N/A"))],
            ["Predicted AQI", str(round(float(prediction.get("predicted_aqi", 0)), 2))
             if prediction.get("predicted_aqi") is not None else "N/A"],
            ["Prediction date", str(prediction.get("prediction_date", "N/A"))],
            ["Source data date", str(prediction.get("source_date", "N/A"))],
            ["Model", str(prediction.get("model", prediction.get("model_name", "Random Forest")))],
            ["Historical test MAE", str(prediction.get("mae", "N/A"))]
        ]
    else:
        prediction_rows = [
            ["Prediction Detail", "Value"],
            ["Status", "Prediction unavailable"]
        ]

    prediction_table = Table(prediction_rows, colWidths=[220, 270])
    prediction_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#087E8B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))
    story.append(prediction_table)

    story.append(Paragraph("General Health Advisory", heading_style))

    if current_aqi != "Unavailable":
        aqi_value = float(current_aqi)

        if aqi_value <= 50:
            advice = "Air quality is good. Normal outdoor activities are generally suitable."
        elif aqi_value <= 100:
            advice = "Air quality is moderate. Unusually sensitive people should consider reducing prolonged outdoor exertion."
        elif aqi_value <= 150:
            advice = "Sensitive groups should reduce prolonged outdoor exertion and monitor symptoms."
        elif aqi_value <= 200:
            advice = "Consider reducing prolonged outdoor activities. Sensitive groups should avoid strenuous outdoor exertion."
        elif aqi_value <= 300:
            advice = "Avoid strenuous outdoor activities. Sensitive people should remain indoors where possible."
        else:
            advice = "Avoid outdoor activity where possible. Follow local public health guidance."

        story.append(Paragraph(advice, normal_style))
    else:
        story.append(Paragraph("Live AQI was unavailable, so no advisory could be generated.", normal_style))

    story.append(Spacer(1, 12))

    story.append(Paragraph("Important Data Limitations", heading_style))
    story.append(Paragraph(
        "Live AQI readings are model-based estimates from Open-Meteo and use "
        "the US AQI scale. They are not direct CPCB ground-station measurements "
        "or official Indian National AQI readings.",
        normal_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The machine learning prediction uses the historical Air Quality Data "
        "in India dataset, which ends on 1 July 2020. Predictions are based on "
        "historical patterns and are not guaranteed future measurements.",
        normal_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Health information in this report is general guidance, not a medical "
        "diagnosis or substitute for professional medical advice.",
        normal_style
    ))

    story.append(Spacer(1, 20))
    story.append(Paragraph(
        "Generated by AirWatch | Smart AQI Monitoring System",
        ParagraphStyle(
            "Footer",
            parent=normal_style,
            alignment=TA_CENTER,
            textColor=colors.grey,
            fontSize=9
        )
    ))

    document.build(story)
    buffer.seek(0)

    return buffer.getvalue()


# --------------------------------------------------
# REPORT GENERATION PAGE
# --------------------------------------------------

try:
    cities = get_available_cities()
except Exception as error:
    cities = ["Bengaluru", "Delhi", "Mumbai"]
    st.warning(f"Could not load the complete city list: {error}")

selected_city = st.selectbox(
    "Select city for report",
    cities,
    index=cities.index("Bengaluru") if "Bengaluru" in cities else 0
)

st.write("")

if st.button("📊 Generate PDF Report", type="primary", use_container_width=True):

    with st.spinner("Collecting live AQI and generating your report..."):

        try:
            live_data = get_live_air_quality(selected_city)

            try:
                prediction = predict_city(selected_city)
            except Exception as prediction_error:
                prediction = None
                st.warning(f"Historical ML prediction unavailable: {prediction_error}")

            pdf_bytes = make_pdf(
                selected_city,
                live_data,
                prediction
            )

            st.session_state["airwatch_pdf"] = pdf_bytes
            st.session_state["airwatch_pdf_city"] = selected_city

            st.success("Your AirWatch PDF report is ready!")

        except Exception as error:
            st.error(f"Could not generate the report: {error}")

if "airwatch_pdf" in st.session_state:

    st.download_button(
        label="⬇️ Download AirWatch PDF Report",
        data=st.session_state["airwatch_pdf"],
        file_name=f"AirWatch_{st.session_state['airwatch_pdf_city']}_Report.pdf",
        mime="application/pdf",
        use_container_width=True
    )

st.divider()

st.caption(
    "AirWatch | Historical ML prediction + model-based live US AQI | "
    "Free project implementation"
)
