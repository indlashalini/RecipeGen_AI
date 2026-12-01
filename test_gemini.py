
import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: API key not found. Check your .env file.")
    raise SystemExit

url = "https://generativelanguage.googleapis.com/v1beta/models"

headers = {
    "x-goog-api-key": api_key
}

try:
    response = requests.get(url, headers=headers, timeout=30)

    print("HTTP Status:", response.status_code)

    if response.status_code == 200:
        print("SUCCESS: Gemini API key is working!")
        data = response.json()

        print("\nAvailable models supporting content generation:")
        for model in data.get("models", []):
            if "generateContent" in model.get(
                "supportedGenerationMethods", []
            ):
                print("-", model.get("name"))

    else:
        print("Gemini API returned an error:")
        print(response.text[:1500])

except requests.exceptions.RequestException as error:
    print("Connection error:", error)
