"""Fast, local recipe matching engine for RecipeGen AI.

This is a deterministic academic prototype. It does not call an external AI API.
It ranks recipes by ingredient coverage and gives priority to the user's main
ingredients, so a supplied mushroom ingredient cannot silently disappear.
"""
from dataclasses import dataclass
from typing import List, Dict, Any
import re

ALIASES = {
    "mushrooms": "mushroom", "button mushrooms": "mushroom",
    "capsicum": "bell pepper", "green chilli": "green chili",
    "chillies": "green chili", "chillies": "green chili",
    "tomatoes": "tomato", "onions": "onion", "potatoes": "potato",
    "eggs": "egg", "rices": "rice", "garlic cloves": "garlic",
    "spring onions": "spring onion", "paneer cubes": "paneer",
}
PANTRY = {"salt", "pepper", "oil", "water"}

RECIPES: List[Dict[str, Any]] = [
    {
        "name": "Garlic Mushroom Rice",
        "description": "A quick, savoury one-pan rice with mushrooms, garlic and gentle spices.",
        "ingredients": ["mushroom", "rice", "onion", "garlic", "oil", "salt", "pepper"],
        "optional": ["spring onion", "soy sauce", "green chili"],
        "steps": [
            "Rinse and cook the rice until just tender. If using leftover rice, loosen the grains.",
            "Slice the mushrooms. Heat oil in a pan and sauté onion and garlic.",
            "Add mushrooms and cook until they release moisture and become lightly browned.",
            "Add salt, pepper and optional soy sauce or green chili.",
            "Fold in the cooked rice, toss for 2–3 minutes and garnish with spring onion."
        ],
        "minutes": 20, "cost": 65, "calories": 360, "protein": 9, "carbs": 62, "fat": 8,
        "cuisine": "Indo-Chinese", "diet": ["Vegetarian", "Vegan"], "skill": "Beginner",
        "tags": ["mushroom", "rice", "quick"]
    },
    {
        "name": "South Indian Mushroom Pepper Fry",
        "description": "Peppery mushroom stir-fry with onion, garlic and curry-style spices.",
        "ingredients": ["mushroom", "onion", "garlic", "oil", "pepper", "salt"],
        "optional": ["curry leaves", "turmeric", "cumin", "green chili"],
        "steps": [
            "Clean and slice the mushrooms. Slice the onion and crush the garlic.",
            "Heat oil; add cumin and curry leaves if available.",
            "Add onion and garlic and sauté until softened.",
            "Add mushrooms, pepper, turmeric and salt. Cook until the mushrooms are tender and the moisture reduces.",
            "Serve hot with rice, dosa or chapati."
        ],
        "minutes": 18, "cost": 55, "calories": 145, "protein": 5, "carbs": 12, "fat": 9,
        "cuisine": "South Indian", "diet": ["Vegetarian", "Vegan"], "skill": "Beginner",
        "tags": ["mushroom", "quick", "side"]
    },
    {
        "name": "Mushroom Vegetable Pulao",
        "description": "A fragrant rice dish that uses mushrooms as a key ingredient.",
        "ingredients": ["mushroom", "rice", "onion", "garlic", "oil", "salt"],
        "optional": ["tomato", "peas", "carrot", "cumin", "turmeric", "green chili"],
        "steps": [
            "Wash the rice and keep it ready. Slice mushrooms and chop the vegetables you have.",
            "Heat oil in a pot; sauté cumin, onion and garlic.",
            "Add mushrooms and optional vegetables. Cook for 3–4 minutes.",
            "Add rice, salt and water in the quantity suitable for your rice.",
            "Cover and cook on low heat until the rice is tender. Rest for five minutes before serving."
        ],
        "minutes": 30, "cost": 75, "calories": 390, "protein": 10, "carbs": 68, "fat": 8,
        "cuisine": "North Indian", "diet": ["Vegetarian", "Vegan"], "skill": "Beginner",
        "tags": ["mushroom", "rice", "one-pot"]
    },
    {
        "name": "Mushroom Masala",
        "description": "Mushrooms simmered in a simple onion-tomato masala.",
        "ingredients": ["mushroom", "onion", "tomato", "garlic", "oil", "salt"],
        "optional": ["ginger", "turmeric", "chili powder", "cumin"],
        "steps": [
            "Slice mushrooms and chop onion and tomato.",
            "Heat oil and cook onion, garlic and ginger until fragrant.",
            "Add tomato and spices; cook until the tomato softens.",
            "Add mushrooms and salt. Cook until tender, stirring occasionally.",
            "Adjust seasoning and serve with rice, roti or bread."
        ],
        "minutes": 25, "cost": 70, "calories": 190, "protein": 6, "carbs": 15, "fat": 12,
        "cuisine": "North Indian", "diet": ["Vegetarian", "Vegan"], "skill": "Beginner",
        "tags": ["mushroom", "gravy"]
    },
    {
        "name": "Tomato Garlic Rice",
        "description": "A tangy rice option when tomato and garlic are available.",
        "ingredients": ["rice", "tomato", "onion", "garlic", "oil", "salt"],
        "optional": ["cumin", "green chili", "coriander"],
        "steps": [
            "Cook rice and let it cool slightly.",
            "Sauté onion and garlic in a little oil.",
            "Add chopped tomato, salt and optional spices; cook until soft.",
            "Mix in rice and toss gently until evenly coated.",
            "Serve warm."
        ],
        "minutes": 20, "cost": 45, "calories": 330, "protein": 7, "carbs": 61, "fat": 6,
        "cuisine": "South Indian", "diet": ["Vegetarian", "Vegan"], "skill": "Beginner",
        "tags": ["rice", "quick"]
    },
    {
        "name": "Vegetable Omelette",
        "description": "A simple egg omelette with chopped vegetables.",
        "ingredients": ["egg", "onion", "tomato", "oil", "salt", "pepper"],
        "optional": ["bell pepper", "green chili", "cheese"],
        "steps": [
            "Beat the eggs with salt and pepper.",
            "Mix in finely chopped onion, tomato and any optional vegetables.",
            "Heat oil in a pan and pour in the mixture.",
            "Cook on medium-low heat until set, flip carefully and cook the other side.",
            "Serve hot."
        ],
        "minutes": 12, "cost": 35, "calories": 220, "protein": 14, "carbs": 7, "fat": 15,
        "cuisine": "Any", "diet": ["Eggetarian"], "skill": "Beginner",
        "tags": ["egg", "quick"]
    },
]

def normalize(item: str) -> str:
    s = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", item.lower())).strip()
    return ALIASES.get(s, s)

def parse_ingredients(text: str) -> List[str]:
    raw = re.split(r"[,;\n]+", text or "")
    result = []
    for part in raw:
        item = normalize(part)
        if item and item not in result:
            result.append(item)
    return result

def generate_recipes(available_text: str, diet: str = "No restriction",
                     cuisine: str = "Any cuisine", max_time: int = 60,
                     budget: int = 500, servings: int = 2,
                     avoid_text: str = "", limit: int = 3) -> List[Dict[str, Any]]:
    available = set(parse_ingredients(available_text))
    avoid = set(parse_ingredients(avoid_text))
    if not available:
        return []

    ranked = []
    for recipe in RECIPES:
        required = set(recipe["ingredients"])
        optional = set(recipe["optional"])
        # Every non-pantry core ingredient must be present for a strong match.
        core = required - PANTRY
        matched_core = core & available
        matched_optional = optional & available
        # Do not show recipes whose named core ingredient conflicts with avoid list.
        all_recipe_ingredients = required | optional
        if avoid & all_recipe_ingredients:
            continue
        if recipe["minutes"] > max_time or recipe["cost"] > budget:
            continue
        if diet not in ("No restriction", "Any") and diet not in recipe["diet"]:
            continue
        if cuisine not in ("Any cuisine", "Any") and recipe["cuisine"] not in (cuisine, "Any"):
            continue

        # Strongly prioritize overlap, and specifically reward a distinctive main ingredient.
        if not matched_core:
            continue
        coverage = len(matched_core) / max(1, len(core))
        score = (len(matched_core) * 5) + (len(matched_optional) * 1.5) + coverage * 3
        if "mushroom" in available and "mushroom" in core:
            score += 12
        if "rice" in available and "rice" in core:
            score += 2
        # Keep user's main ingredient visible in the actual ingredient list.
        matched = sorted((required | optional) & available)
        missing = sorted((required - available) - PANTRY)
        item = dict(recipe)
        item.update({
            "score": round(score, 2),
            "matched_ingredients": matched,
            "missing_ingredients": missing,
            "servings_requested": servings,
            "coverage_percent": round(100 * len(matched_core) / max(1, len(core))),
            "available_ingredients": sorted(available),
        })
        ranked.append(item)

    ranked.sort(key=lambda x: (x["score"], x["coverage_percent"], -x["minutes"]), reverse=True)
    return ranked[:limit]

def generate_recipe(available_text: str, **kwargs):
    results = generate_recipes(available_text, limit=1, **kwargs)
    return results[0] if results else None
