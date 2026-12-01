
import re

# --------------------------------------------------
# RECIPEGEN AI - LOCAL RECIPE ENGINE
# --------------------------------------------------

PANTRY_STAPLES = {
    "salt", "water", "oil", "cooking oil",
    "pepper", "black pepper"
}

ALIASES = {
    "mushrooms": "mushroom",
    "button mushrooms": "mushroom",
    "tomatoes": "tomato",
    "onions": "onion",
    "potatoes": "potato",
    "chillies": "chilli",
    "green chillies": "green chilli",
    "green chili": "green chilli",
    "green chilies": "green chilli",
    "capsicum": "bell pepper",
    "bell peppers": "bell pepper",
    "rices": "rice",
    "eggs": "egg",
    "garlic cloves": "garlic",
    "spring onions": "spring onion",
    "paneer cubes": "paneer",
}

RECIPES = [
    {
        "name": "Garlic Mushroom Rice",
        "description": "A quick and flavourful mushroom rice with garlic.",
        "cuisine": "Indo-Chinese",
        "diet": ["Vegetarian", "Vegan"],
        "minutes": 25,
        "cost": 110,
        "core": ["mushroom", "rice", "onion", "garlic"],
        "optional": ["spring onion", "soy sauce", "green chilli"],
        "calories": 320, "protein": 9, "carbs": 55, "fat": 7,
        "steps": [
            "Wash and cook the rice.",
            "Heat oil and sauté garlic and onion.",
            "Add mushrooms and cook until tender.",
            "Add cooked rice and seasonings.",
            "Mix well and serve hot."
        ]
    },
    {
        "name": "South Indian Mushroom Pepper Fry",
        "description": "A spicy mushroom preparation with black pepper.",
        "cuisine": "South Indian",
        "diet": ["Vegetarian", "Vegan"],
        "minutes": 30,
        "cost": 120,
        "core": ["mushroom", "onion", "garlic", "pepper"],
        "optional": ["curry leaves", "turmeric", "cumin", "green chilli"],
        "calories": 210, "protein": 7, "carbs": 18, "fat": 12,
        "steps": [
            "Clean and slice the mushrooms.",
            "Heat oil and sauté onion and garlic.",
            "Add mushrooms and cook until soft.",
            "Add pepper and other seasonings.",
            "Cook until lightly browned and serve."
        ]
    },
    {
        "name": "Mushroom Vegetable Pulao",
        "description": "A one-pot rice dish with mushrooms and vegetables.",
        "cuisine": "North Indian",
        "diet": ["Vegetarian", "Vegan"],
        "minutes": 35,
        "cost": 140,
        "core": ["mushroom", "rice", "onion", "garlic"],
        "optional": ["tomato", "peas", "carrot", "cumin", "green chilli"],
        "calories": 350, "protein": 10, "carbs": 61, "fat": 8,
        "steps": [
            "Wash the rice and prepare the vegetables.",
            "Sauté onion and garlic in a pot.",
            "Add mushrooms and vegetables.",
            "Add rice, water and seasonings.",
            "Cook until the rice is tender."
        ]
    },
    {
        "name": "Mushroom Masala",
        "description": "A tomato-based mushroom curry with Indian spices.",
        "cuisine": "North Indian",
        "diet": ["Vegetarian", "Vegan"],
        "minutes": 30,
        "cost": 130,
        "core": ["mushroom", "onion", "tomato", "garlic"],
        "optional": ["ginger", "turmeric", "chilli powder", "cumin"],
        "calories": 230, "protein": 8, "carbs": 20, "fat": 13,
        "steps": [
            "Slice mushrooms, onion and tomato.",
            "Sauté onion and garlic.",
            "Add tomato and spices.",
            "Add mushrooms and cook until tender.",
            "Serve hot with rice or bread."
        ]
    },
    {
        "name": "Tomato Garlic Rice",
        "description": "Simple rice tossed with tomato and garlic.",
        "cuisine": "South Indian",
        "diet": ["Vegetarian", "Vegan"],
        "minutes": 25,
        "cost": 90,
        "core": ["rice", "tomato", "onion", "garlic"],
        "optional": ["cumin", "green chilli", "coriander"],
        "calories": 300, "protein": 7, "carbs": 57, "fat": 6,
        "steps": [
            "Cook the rice and keep it aside.",
            "Heat oil and sauté garlic and onion.",
            "Add chopped tomatoes and cook.",
            "Add rice and seasonings.",
            "Mix gently and serve."
        ]
    },
    {
        "name": "Vegetable Omelette",
        "description": "An egg-based meal with chopped vegetables.",
        "cuisine": "Mediterranean",
        "diet": ["Eggetarian", "High-protein"],
        "minutes": 15,
        "cost": 80,
        "core": ["egg", "onion", "tomato"],
        "optional": ["bell pepper", "green chilli", "cheese"],
        "calories": 220, "protein": 14, "carbs": 8, "fat": 15,
        "steps": [
            "Beat the eggs in a bowl.",
            "Chop the vegetables.",
            "Mix vegetables with the eggs.",
            "Cook in a lightly oiled pan.",
            "Flip carefully and serve."
        ]
    }
]


def normalize(item):
    """Standardize ingredient names."""
    value = str(item).lower().strip()
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    value = " ".join(value.split())
    return ALIASES.get(value, value)


def parse_ingredients(text):
    """Convert comma, semicolon or newline separated text to a list."""
    if not text:
        return []

    items = re.split(r"[,;\n]+", str(text))

    return list(dict.fromkeys(
        normalize(item) for item in items if normalize(item)
    ))


def ingredient_matches(required, available):
    """Use normalized exact or safe singular matching."""
    required = normalize(required)

    for item in available:
        item = normalize(item)

        if required == item:
            return True

        if required.endswith("s") and required[:-1] == item:
            return True

        if item.endswith("s") and item[:-1] == required:
            return True

    return False


def generate_recipes(
    ingredients,
    diet="No restriction",
    cuisine="Any cuisine",
    max_time=45,
    budget=200,
    servings=2,
    avoid_text="",
    limit=4
):
    available = set(parse_ingredients(ingredients))
    avoided = set(parse_ingredients(avoid_text))

    if not available:
        return []

    results = []

    for recipe in RECIPES:
        core = recipe["core"]
        optional = recipe["optional"]
        all_items = core + optional

        # Strict exclusion check
        if any(
            ingredient_matches(item, avoided)
            for item in all_items
        ):
            continue

        # Dietary preference check
        if diet not in ("No restriction", "High-protein"):
            if diet not in recipe["diet"]:
                continue

        if diet == "High-protein":
            if recipe["protein"] < 10:
                continue

        # Cuisine preference check
        if cuisine != "Any cuisine":
            if recipe["cuisine"] != cuisine:
                continue

        # Time and budget checks
        if recipe["minutes"] > max_time:
            continue

        if recipe["cost"] > budget:
            continue

        # Find available core ingredients
        matched_core = [
            item for item in core
            if ingredient_matches(item, available)
        ]

        if not matched_core:
            continue

        # Find available optional ingredients
        matched_optional = [
            item for item in optional
            if ingredient_matches(item, available)
        ]

        # Find missing essential ingredients
        missing_core = [
            item for item in core
            if item not in PANTRY_STAPLES
            and not ingredient_matches(item, available)
        ]

        # Find missing optional ingredients
        missing_optional = [
            item for item in optional
            if item not in PANTRY_STAPLES
            and not ingredient_matches(item, available)
        ]

        # Combined shopping list
        missing = missing_core + missing_optional

        # Calculate ingredient coverage
        coverage = round(
            len(matched_core) / max(len(core), 1) * 100
        )

        # Calculate recipe ranking score
        score = (
            len(matched_core) * 10
            + len(matched_optional) * 3
            + coverage / 10
        )

        # Build a complete ingredient list
        ingredient_list = core + matched_optional

        results.append({
            "name": recipe["name"],
            "description": recipe["description"],
            "minutes": recipe["minutes"],
            "cost": recipe["cost"],
            "calories": recipe["calories"],
            "protein": recipe["protein"],
            "carbs": recipe["carbs"],
            "fat": recipe["fat"],
            "ingredients": ingredient_list,
            "matched_ingredients": matched_core + matched_optional,
            "missing_ingredients": missing,
            "missing_core_ingredients": missing_core,
            "missing_optional_ingredients": missing_optional,
            "coverage_percent": coverage,
            "steps": recipe["steps"],
            "servings_requested": servings,
            "available_ingredients": list(available),
            "source": "Local recipe engine",
            "_score": score
        })

    # Rank recipes by matching score
    results.sort(
        key=lambda item: item["_score"],
        reverse=True
    )

    # Remove internal ranking score
    for item in results:
        item.pop("_score", None)

    return results[:limit]


def generate_recipe(ingredients, **kwargs):
    """Return the best matching recipe."""
    recipes = generate_recipes(
        ingredients,
        limit=1,
        **kwargs
    )

    return recipes[0] if recipes else None
