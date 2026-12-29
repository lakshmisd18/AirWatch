import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load the project's .env file
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("AIRWATCH_GEMINI_MODEL", "gemini-4-hydrogen")

print("\nAIRWATCH GEMINI CONNECTION TEST")
print("-" * 40)

if not API_KEY:
    print("FAILED: GEMINI_API_KEY was not found in .env")
    raise SystemExit(1)

print(f"Model configured: {MODEL}")
print("Sending one test request...")

try:
    client = genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )

    response = client.models.generate_content(
        model=MODEL,
        contents="Reply with exactly: AirWatch AI is working."
    )

    print("\nSUCCESS!")
    print("Gemini response:")
    print(response.text)

    client.close()

except Exception as error:
    print("\nGEMINI CONNECTION FAILED")
    print("Error type:", type(error).__name__)
    print("Details:", str(error)[:1000])

print("\nTEST FINISHED")