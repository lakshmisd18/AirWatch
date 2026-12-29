def aqi_category(aqi):
    if aqi is None:
        return "Unknown"
    try:
        value = float(aqi)
    except (TypeError, ValueError):
        return "Unknown"
    if value < 0:
        return "Unknown"
    if value <= 50:
        return "Good"
    if value <= 100:
        return "Satisfactory"
    if value <= 200:
        return "Moderate"
    if value <= 300:
        return "Poor"
    if value <= 400:
        return "Very Poor"
    return "Severe"


def category_color(category):
    return {
        "Good": "#2e8b57",
        "Satisfactory": "#9acd32",
        "Moderate": "#e6b800",
        "Poor": "#e67e22",
        "Very Poor": "#d35400",
        "Severe": "#c0392b",
    }.get(category, "#7f8c8d")
