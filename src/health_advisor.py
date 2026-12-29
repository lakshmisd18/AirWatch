from src.aqi_calculator import aqi_category

ADVICE = {
    "Good": "Air quality is considered satisfactory. Usual outdoor activities are generally fine.",
    "Satisfactory": "Sensitive people may experience minor discomfort. People with respiratory or heart conditions should monitor symptoms.",
    "Moderate": "People with asthma or other respiratory conditions should reduce prolonged or heavy outdoor exertion if symptoms occur.",
    "Poor": "Reduce prolonged outdoor exertion. Children, older adults, and people with heart or lung conditions should take extra care.",
    "Very Poor": "Avoid strenuous outdoor activity. Keep windows closed when outdoor air is worse and use cleaner indoor air where possible.",
    "Severe": "Avoid outdoor physical activity as much as possible. Follow local public-health guidance and seek medical help for severe symptoms."
}

PROFILE_ADVICE = {
    "General Public": "Limit strenuous outdoor activity when air quality is Poor or worse.",
    "Children": "Consider reducing prolonged outdoor play during Poor, Very Poor, or Severe conditions.",
    "Elderly": "Avoid heavy outdoor exertion during elevated pollution and follow your clinician's advice.",
    "Asthma / Respiratory Patients": "Follow your prescribed action plan, carry prescribed reliever medication, and avoid triggers.",
    "Outdoor Workers / Athletes": "Reschedule or reduce intense outdoor work or training when pollution is high."
}

def get_advisory(aqi, profile="General Public"):
    category = aqi_category(aqi)
    return {
        "category": category,
        "general_advice": ADVICE.get(category, "AQI is unavailable; check a reliable local source."),
        "profile_advice": PROFILE_ADVICE.get(profile, PROFILE_ADVICE["General Public"]),
        "disclaimer": "General information only; not a medical diagnosis or substitute for professional medical advice."
    }

if __name__ == "__main__":
    for value in [35, 75, 150, 250, 350, 450]:
        print(value, get_advisory(value))
