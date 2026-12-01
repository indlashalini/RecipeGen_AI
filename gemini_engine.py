
import json
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.1-flash-lite"

API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL}:generateContent"
)


def _extract_json(text):
    """Extract JSON even if the model adds Markdown fences."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Gemini did not return valid JSON.")

    return json.loads(text[start:end + 1])


def generate_ai_recipes(
    ingredients,
    diet="No restriction",
    cuisine="Any cuisine",
    max_time=45,
    budget=200,
    servings=2,
    avoid_text="",
    limit=4
):
    """Generate personalized recipes using the Gemini REST API."""

    if not API_KEY:
        raise RuntimeError(
            "Gemini API key not found. Check your .env file."
        )

    prompt = f"""
You are RecipeGen AI, an expert Indian chef and practical
food-waste reduction assistant.

USER INPUT:
Available ingredients: {ingredients}
Diet preference: {diet}
Cuisine preference: {cuisine}
Maximum cooking time: {max_time} minutes
Approximate total budget: INR {budget}
Number of servings: {servings}
Ingredients to avoid: {avoid_text or "None specified"}

TASK:
Generate up to {limit} distinct, practical recipes.

STRICT RULES:
1. Prioritize ingredients the user already has.
2. Never claim the user owns an ingredient they did not enter.
3. List additional ingredients separately as missing ingredients.
4. Do not include ingredients listed in the avoid field.
5. Respect the diet preference. Treat allergies and avoid entries
   conservatively; do not suggest a recipe if an avoided ingredient
   is essential to it.
6. Respect the requested cuisine where practical.
7. Keep estimated cooking time within the user's limit.
8. Keep estimated total ingredient cost within the budget where
   reasonably possible. If not possible, say so in the description.
9. Scale ingredient quantities to the requested servings.
10. Do not invent medical or guaranteed nutrition claims.
11. Nutrition and cost must be approximate estimates.
12. Give clear, realistic cooking instructions.
13. Prefer recipes that use the user's actual ingredients together.

RETURN FORMAT:
Return ONLY valid JSON, with this structure:

{{
  "recipes": [
    {{
      "name": "Recipe name",
      "description": "Short description",
      "minutes": 25,
      "cost": 100,
      "calories": 250,
      "protein": 8,
      "carbs": 40,
      "fat": 5,
      "matched_ingredients": ["rice", "mushroom"],
      "missing_ingredients": ["salt"],
      "steps": [
        "First cooking step",
        "Second cooking step"
      ]
    }}
  ]
}}

All nutrition values are per serving.
Cost is an approximate total cost for all servings.
Return no more than {limit} recipes.
If no safe and practical recipe can be made, return
{{"recipes": []}}.
"""

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 5000,
            "responseMimeType": "application/json"
        }
    }

    try:
        response = requests.post(
            API_URL,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": API_KEY
            },
            json=payload,
            timeout=90
        )

        if response.status_code != 200:
            try:
                detail = response.json()["error"]["message"]
            except (ValueError, KeyError, TypeError):
                detail = response.text[:1000]

            raise RuntimeError(
                f"Gemini API error ({response.status_code}): {detail}"
            )

        data = response.json()
        candidates = data.get("candidates", [])

        if not candidates:
            raise RuntimeError(
                "Gemini returned no recipes. Try again with different ingredients."
            )

        parts = candidates[0].get("content", {}).get("parts", [])
        generated_text = "".join(
            part.get("text", "") for part in parts
        )

        result = _extract_json(generated_text)
        recipes = result.get("recipes", [])

        clean_recipes = []

        for recipe in recipes[:limit]:
            if not isinstance(recipe, dict):
                continue

            name = str(recipe.get("name", "AI Recipe")).strip()
            steps = recipe.get("steps", [])

            if not isinstance(steps, list) or not steps:
                continue

            clean_recipes.append({
                "name": name,
                "description": str(recipe.get("description", "")),
                "minutes": max(1, int(recipe.get("minutes", 30))),
                "cost": max(0, int(recipe.get("cost", 0))),
                "calories": max(0, int(recipe.get("calories", 0))),
                "protein": max(0, float(recipe.get("protein", 0))),
                "carbs": max(0, float(recipe.get("carbs", 0))),
                "fat": max(0, float(recipe.get("fat", 0))),
                "matched_ingredients": recipe.get(
                    "matched_ingredients", []
                ),
                "missing_ingredients": recipe.get(
                    "missing_ingredients", []
                ),
                "steps": [str(step) for step in steps],
                "coverage_percent": 0,
                "source": "Gemini AI",
            })

        return clean_recipes

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "Gemini took too long to respond. Please try again."
        )

    except requests.exceptions.RequestException as error:
        raise RuntimeError(f"Network connection failed: {error}")

    except (ValueError, TypeError, KeyError) as error:
        raise RuntimeError(
            f"Could not process Gemini's recipe response: {error}"
        )
