
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.1-flash-lite"
if not API_KEY:
    raise SystemExit("API key missing. Check your .env file.")

url = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL}:generateContent"
)

headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": API_KEY
}

payload = {
    "contents": [
        {
            "parts": [
                {
                    "text": """
                    You are an expert Indian chef.

                    Create one practical recipe using ONLY these
                    available ingredients:
                    - Mushroom
                    - Rice

                    You may use water and basic salt if necessary.
                    Do not assume onion, garlic, oil or other
                    ingredients are available.

                    Return:
                    1. Recipe name
                    2. Preparation time
                    3. Ingredients with quantities
                    4. Numbered cooking instructions
                    5. Approximate calories per serving

                    Be realistic and do not invent ingredients.
                    """
                }
            ]
        }
    ],
    "generationConfig": {
        "temperature": 0.4,
        "maxOutputTokens": 1200
    }
}

try:
    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=60
    )

    print("HTTP Status:", response.status_code)

    if response.status_code == 200:
        result = response.json()
        recipe = result["candidates"][0]["content"]["parts"][0]["text"]

        print("\n===== RECIPEGEN AI OUTPUT =====\n")
        print(recipe)
        print("\n===== AI GENERATION SUCCESSFUL =====")

    else:
        print("API Error:")
        print(response.text[:2000])

except requests.exceptions.RequestException as error:
    print("Connection error:", error)

except (KeyError, IndexError, TypeError):
    print("Unexpected API response:")
    print(response.text[:2000])
