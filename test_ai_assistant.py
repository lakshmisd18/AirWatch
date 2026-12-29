
from pathlib import Path
import os
import time

from dotenv import load_dotenv
from google import genai

from src.area_air_quality import get_bengaluru_area_readings
from src.live_air_quality import get_live_air_quality
from src.predictor import predict_city

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
PRIMARY_MODEL = os.getenv("AIRWATCH_GEMINI_MODEL", "gemini-4-hydrogen")

if not API_KEY:
    raise SystemExit("GEMINI_API_KEY missing in .env")

client = genai.Client(api_key=API_KEY)


def generate_with_fallback(prompt):
    models = [
        PRIMARY_MODEL,
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
    ]

    for model in dict.fromkeys(models):
        print(f"\nTrying model: {model}")

        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                )

                if response.text:
                    print(f"SUCCESS using {model}")
                    return response.text

                print("Empty response received.")

            except Exception as error:
                message = str(error)
                print(f"Attempt {attempt} failed: {message}")

                temporary = any(
                    code in message
                    for code in ["503", "429", "500", "UNAVAILABLE"]
                )

                if not temporary:
                    break

                if attempt < 3:
                    wait = attempt * 4
                    print(f"Retrying in {wait} seconds...")
                    time.sleep(wait)

        print(f"Moving to next model after {model}.")

    raise RuntimeError(
        "All configured Gemini models failed. "
        "Check the error messages above."
    )


print("\n========================================")
print("       AIRWATCH AI ASSISTANT TEST")
print("========================================")

# 1. Test Gemini
print("\n1. Testing Gemini API...")

try:
    result = generate_with_fallback(
        "Reply with exactly: AirWatch AI connection successful."
    )
    print(result)
except Exception as error:
    raise SystemExit(f"Gemini connection failed: {error}")


# 2. Area AQI
print("\n2. Testing Bengaluru area AQI...")

try:
    areas, errors = get_bengaluru_area_readings(
        ["Whitefield", "Electronic City", "Indiranagar"]
    )

    if areas.empty:
        area_context = "Area readings unavailable."
        print(area_context)
    else:
        area_context = areas[
            ["Area", "US AQI", "Category", "PM2.5"]
        ].to_string(index=False)

        print(area_context)
        print("PASS: Area AQI")

except Exception as error:
    area_context = "Area readings unavailable."
    print("Area AQI error:", error)


# 3. Live AQI
print("\n3. Testing live Bengaluru AQI...")

try:
    live = get_live_air_quality("Bengaluru")
    live_context = str(live.get("current", {}))
    print(live_context)
    print("PASS: Live AQI")
except Exception as error:
    live_context = "Live AQI unavailable."
    print("Live AQI error:", error)


# 4. Historical ML prediction
print("\n4. Testing ML prediction...")

try:
    prediction = predict_city("Bengaluru")
    prediction_context = str(prediction)
    print(prediction_context)
    print("PASS: ML prediction")
except Exception as error:
    prediction_context = "Prediction unavailable."
    print("Prediction error:", error)


# 5. Generate final AI answer
print("\n5. Testing AI-generated answer...")

prompt = f"""
You are the AirWatch AI Assistant.

Use the retrieved project information below.

AREA AQI:
{area_context}

LIVE AQI:
{live_context}

HISTORICAL MACHINE LEARNING PREDICTION:
{prediction_context}

Question:
Summarize the available Bengaluru neighbourhood AQI readings.
Explain the live Bengaluru AQI and the machine-learning prediction.

Rules:
- Do not invent missing values.
- Clearly label live values as US AQI.
- Distinguish live readings from historical ML predictions.
- The historical training dataset ends on 2020-07-01.
- Do not describe the historical prediction as today's forecast.
"""

try:
    answer = generate_with_fallback(prompt)

    print("\n========== AIRWATCH AI RESPONSE ==========")
    print(answer)
    print("==========================================")
    print("\nPASS: AI-generated answer")

except Exception as error:
    print("\nFAIL: AI-generated answer")
    print(error)


print("\n========================================")
print("       AI ASSISTANT TEST FINISHED")
print("========================================")
