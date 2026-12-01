
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from datetime import date

import requests
import streamlit as st
from dotenv import load_dotenv

from recipe_engine import generate_recipes, parse_ingredients


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

st.set_page_config(
    page_title="RecipeGen AI",
    page_icon="🥬",
    layout="wide"
)

GEMINI_MODEL = "gemini-3.1-flash-lite"

GEMINI_API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

DB = Path(__file__).with_name("recipegen.db")


# --------------------------------------------------
# CUSTOM DESIGN
# --------------------------------------------------

st.markdown("""

<style>

/* Main application background */
.stApp {
    background: linear-gradient(120deg, #fbfaf4, #f1f7ef);
    color: #26352d !important;
}

/* Main headings */
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp h5,
.stApp h6 {
    color: #174b3b !important;
    font-weight: 700 !important;
}

/* Paragraphs and general text */
.stApp p,
.stApp li,
.stApp label,
.stMarkdown,
.stMarkdown p {
    color: #35463d !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #f3f1e7;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {
    color: #35463d !important;
}

/* Green hero banner */
.hero {
    background: #174b3b;
    color: white;
    padding: 28px 32px;
    border-radius: 20px;
    margin-bottom: 18px;
}

.hero h1,
.hero h2,
.hero h3,
.hero p {
    color: #ffffff !important;
}

.hero h1 {
    font-size: 2.5rem;
    margin: 0 0 8px 0;
}

.hero p {
    margin: 0;
}

/* Recipe cards */
.recipe-card {
    background: white;
    color: #26352d;
    border: 1px solid #e5e8df;
    border-radius: 18px;
    padding: 22px;
    margin: 12px 0;
}

.recipe-card h1,
.recipe-card h2,
.recipe-card h3,
.recipe-card p,
.recipe-card li {
    color: #26352d !important;
}

/* Small descriptions */
.small-note {
    color: #637166 !important;
    font-size: .9rem;
}

/* Input labels */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p {
    color: #35463d !important;
}

/* Primary buttons */
div.stButton > button[kind="primary"] {
    background: #205b43;
    border-color: #205b43;
    color: white !important;
}

/* Secondary buttons */
div.stButton > button {
    color: #205b43;
}

/* Info and success messages */
[data-testid="stAlert"] p {
    color: inherit !important;
}

</style>
</>

""", unsafe_allow_html=True)



# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def init_db():
    with sqlite3.connect(DB) as con:

        # Saved recipes
        con.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                recipe_json TEXT
            )
        """)

        # Smart pantry storage
        con.execute("""
            CREATE TABLE IF NOT EXISTS pantry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ingredient TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                expiry_date TEXT NOT NULL,
                added_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_favorite(recipe):
    with sqlite3.connect(DB) as con:
        con.execute(
            """
            INSERT OR REPLACE INTO favorites(name, recipe_json)
            VALUES (?, ?)
            """,
            (recipe["name"], json.dumps(recipe))
        )


def get_favorites():
    with sqlite3.connect(DB) as con:
        rows = con.execute(
            """
            SELECT recipe_json
            FROM favorites
            ORDER BY id DESC
            """
        ).fetchall()

    return [json.loads(row[0]) for row in rows]


def delete_favorite(name):
    with sqlite3.connect(DB) as con:
        con.execute(
            "DELETE FROM favorites WHERE name = ?",
            (name,)
        )


# --------------------------------------------------
# SMART PANTRY FUNCTIONS
# --------------------------------------------------

def add_pantry_item(ingredient, quantity, unit, expiry_date):
    with sqlite3.connect(DB) as con:
        con.execute(
            """
            INSERT INTO pantry (ingredient, quantity, unit, expiry_date)
            VALUES (?, ?, ?, ?)
            """,
            (ingredient.strip(), quantity, unit, expiry_date)
        )


def get_pantry_items():
    with sqlite3.connect(DB) as con:
        rows = con.execute(
            """
            SELECT id, ingredient, quantity, unit, expiry_date
            FROM pantry
            ORDER BY expiry_date ASC
            """
        ).fetchall()

    return [
        {
            "id": row[0],
            "ingredient": row[1],
            "quantity": row[2],
            "unit": row[3],
            "expiry_date": row[4]
        }
        for row in rows
    ]



# --------------------------------------------------
# EXPIRY-BASED INGREDIENT PRIORITY
# --------------------------------------------------

def get_expiring_ingredients():
    today = date.today()
    pantry_items = get_pantry_items()

    priority_ingredients = []

    for item in pantry_items:
        expiry = date.fromisoformat(item["expiry_date"])
        days_left = (expiry - today).days

        if 0 <= days_left <= 7 and item["quantity"] > 0:
            priority_ingredients.append({
                "ingredient": item["ingredient"],
                "quantity": item["quantity"],
                "unit": item["unit"],
                "days_left": days_left
            })

    return sorted(
        priority_ingredients,
        key=lambda x: x["days_left"]
    )

def delete_pantry_item(item_id):
    with sqlite3.connect(DB) as con:
        con.execute(
            "DELETE FROM pantry WHERE id = ?",
            (item_id,)
        )


# Initialize database
init_db()


# --------------------------------------------------
# INGREDIENT UTILITIES
# --------------------------------------------------

PANTRY_STAPLES = {
    "salt",
    "water",
    "oil",
    "cooking oil",
    "pepper",
    "black pepper",
    "turmeric",
    "turmeric powder",
    "red chilli powder",
    "red chili powder",
    "chilli powder",
    "chili powder",
    "cumin",
    "cumin seeds",
    "coriander powder"
}


def clean_name(value):
    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return " ".join(value.split())


def ingredient_name(item):
    """
    Convert AI-generated ingredient descriptions into
    comparable ingredient names.

    Examples:
    1 cup rice (available)       -> rice
    150g mushroom (available)    -> mushroom
    2 medium tomatoes            -> tomato
    1 tbsp oil (pantry staple)   -> oil
    4 cloves garlic, minced      -> garlic
    """

    value = str(item).lower().strip()

    # Remove AI-generated annotations.
    value = re.sub(r"\([^)]*\)", " ", value)

    value = re.sub(
        r"\b(available|pantry staple)\b",
        " ",
        value
    )

    value = clean_name(value)

    # Remove leading quantities and units.
    value = re.sub(
        r"^\d+(\.\d+)?\s*"
        r"(cups?|tbsp|tablespoons?|tsp|teaspoons?|"
        r"grams?|g|kg|ml|litres?|liters?|pieces?|"
        r"cloves?|pinches?|bunches?)?\s*",
        "",
        value
    )

    # Remove common size and preparation descriptions.
   
    # Remove common size and preparation descriptions.
    value = re.sub(
        r"\b(large|medium|small|fresh|finely|roughly|"
        r"chopped|sliced|minced|crushed|grated|diced|"
        r"pureed|peeled|soaked|boiled|cooked|"
        r"thinly|thickly|quartered|halved|shredded|"
        r"to taste|as needed)\b",
        " ",
        value
    )


    value = " ".join(value.split())

    aliases = {
        "mushrooms": "mushroom",
        "button mushrooms": "mushroom",
        "tomatoes": "tomato",
        "onions": "onion",
        "potatoes": "potato",
        "green chillies": "green chilli",
        "green chilies": "green chilli",
        "chillies": "chilli",
        "chilies": "chilli",
        "basmati rice": "rice",
        "garlic cloves": "garlic",
        "eggs": "egg",
        "spring onions": "spring onion"
    }

    return aliases.get(value, value)


def is_pantry_staple(item):
    return ingredient_name(item) in PANTRY_STAPLES


def is_available(item, available):
    """
    Check whether an ingredient is available in the user's
    kitchen or is a common pantry staple.
    """

    name = ingredient_name(item)

    if name in PANTRY_STAPLES:
        return True

    available_names = {
        ingredient_name(value)
        for value in available
    }

    return name in available_names



# --------------------------------------------------
# GEMINI AI RECIPE GENERATION
# --------------------------------------------------

def generate_ai_recipes(
    ingredients,
    diet,
    cuisine,
    max_time,
    budget,
    servings,
    avoid_text
):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "Gemini API key not found. Check your .env file."
        )

   
    # Ingredients entered manually by the user
    available = [
        clean_name(item)
        for item in ingredients.split(",")
        if clean_name(item)
    ]

    # Find pantry ingredients expiring within 7 days
    expiring_items = get_expiring_ingredients()

    # Add expiring pantry ingredients to available ingredients
    priority_names = [
        clean_name(item["ingredient"])
        for item in expiring_items
    ]

    available = list(dict.fromkeys(available + priority_names))

    # Prepare expiry information for Gemini
    expiry_priority = "\n".join(
        [
            f"- {item['ingredient']}: "
            f"{item['quantity']} {item['unit']}, "
            f"expires in {item['days_left']} day(s)"
            for item in expiring_items
        ]
    )

    if not expiry_priority:
        expiry_priority = "No ingredients are expiring within 7 days."

    avoided = [
        clean_name(item)
        for item in avoid_text.split(",")
        if clean_name(item)
    ]

    if not available:
        raise ValueError(
            "Please enter ingredients or add ingredients to your pantry."
        )


    prompt = f"""
You are RecipeGen AI, an intelligent personalized cooking assistant.

Generate exactly 3 practical and different recipes.

USER INFORMATION:

Available ingredients: {available}

EXPIRY PRIORITY INGREDIENTS:

{expiry_priority}

IMPORTANT:
- Prioritize ingredients that expire soon.
- Use ingredients expiring within 1-3 days first.
- Prefer recipes that combine multiple expiring ingredients.
- Never recommend using already-expired ingredients.
- Ingredients from the pantry are available to the user.

Diet preference: {diet}
Cuisine preference: {cuisine}
Maximum cooking time: {max_time} minutes
Approximate total budget: Indian Rupees {budget}
Number of servings: {servings}
Ingredients to strictly avoid: {avoided}

IMPORTANT RECIPE RULES:

1. Prioritize ingredients already available to the user.
2. Never include explicitly avoided ingredients.
3. Follow the selected dietary preference.
4. Respect the maximum cooking time.
5. Keep the estimated total recipe cost within the budget.
6. Avoid expensive or unusual ingredients.
7. Common pantry staples such as water, salt and oil may be assumed.
8. Give realistic ingredient quantities for the requested servings.
9. Give clear, practical cooking instructions.
10. Do not claim an ingredient is available unless the user entered it
    or it is a common pantry staple.
11. Clearly distinguish ingredients the user has from ingredients
    they may need to buy.
12. Recipes should be meaningfully different from each other.
13. Nutrition and cost are estimates, not verified measurements.

Return ONLY valid JSON.
Do not include Markdown or additional explanations.

Use exactly this structure:

{{
  "recipes": [
    {{
      "name": "Recipe name",
      "description": "Short description",
      "minutes": 25,
      "cost": 100,
      "calories": 250,
      "protein": 8,
      "carbs": 35,
      "fat": 9,
      "ingredients": [
        "1 cup rice",
        "200 g mushroom",
        "1 tsp salt"
      ],
      "steps": [
        "First cooking step",
        "Second cooking step"
      ]
    }}
  ]
}}
"""

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json"
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json"
        }
    }

    response = None

    # Retry once if Gemini temporarily returns server overload.
    for attempt in range(2):

        response = requests.post(
            GEMINI_API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code != 503:
            break

        if attempt == 0:
            time.sleep(2)

    if response is None or response.status_code != 200:
        if response is None:
            raise RuntimeError("Gemini did not return a response.")

        raise RuntimeError(
            f"Gemini API error ({response.status_code}): "
            f"{response.text[:500]}"
        )

    result = response.json()

    try:
        ai_text = (
            result["candidates"][0]["content"]["parts"][0]["text"]
        )

        data = json.loads(ai_text)
        generated = data["recipes"]

        if not isinstance(generated, list):
            raise ValueError("Recipes must be a list.")

    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise ValueError(
            "Gemini returned an unexpected recipe format. "
            "Please try again."
        )

    final_recipes = []
    seen_names = set()

    for recipe in generated[:3]:

        if not isinstance(recipe, dict):
            continue

        recipe_ingredients = recipe.get("ingredients", [])

        if not isinstance(recipe_ingredients, list):
            continue

        # Keep only valid text ingredients.
        recipe_ingredients = [
            str(item).strip()
            for item in recipe_ingredients
            if isinstance(item, str) and item.strip()
        ]

        if not recipe_ingredients:
            continue

        # ------------------------------------------
        # AVOIDANCE VALIDATION
        # ------------------------------------------

        recipe_ingredient_names = {
            ingredient_name(item)
            for item in recipe_ingredients
        }

        avoided_names = {
            ingredient_name(item)
            for item in avoided
        }

        if recipe_ingredient_names.intersection(avoided_names):
            continue

        # ------------------------------------------
        # TIME AND BUDGET VALIDATION
        # ------------------------------------------

        try:
            minutes = int(recipe.get("minutes", 0))
            cost = float(recipe.get("cost", 0))

            calories = round(float(recipe.get("calories", 0)))
            protein = round(float(recipe.get("protein", 0)), 1)
            carbs = round(float(recipe.get("carbs", 0)), 1)
            fat = round(float(recipe.get("fat", 0)), 1)

        except (ValueError, TypeError):
            continue

        if minutes <= 0 or minutes > max_time:
            continue

        if cost < 0 or cost > budget:
            continue

        if any(
            value < 0
            for value in [calories, protein, carbs, fat]
        ):
            continue

        # ------------------------------------------
        # INGREDIENT MATCHING
        # ------------------------------------------

        matched = []
        missing = []
        pantry_ingredients = []

        for item in recipe_ingredients:

            if is_pantry_staple(item):

                pantry_ingredients.append(item)

            elif is_available(item, available):

                matched.append(item)

            else:

                missing.append(item)

        # ------------------------------------------
        # ACCURATE INGREDIENT COVERAGE
        # ------------------------------------------

        # Pantry staples are excluded from the calculation.
        non_pantry_count = (
            len(recipe_ingredients) - len(pantry_ingredients)
        )

        coverage = round(
            len(matched) / max(non_pantry_count, 1) * 100
        )

        # ------------------------------------------
        # DUPLICATE RECIPE CHECK
        # ------------------------------------------

        name = str(
            recipe.get("name", "AI Recipe")
        ).strip()

        if not name:
            name = "AI Recipe"

        normalized_name = clean_name(name)

        if normalized_name in seen_names:
            continue

        seen_names.add(normalized_name)

        # ------------------------------------------
        # FINAL RECIPE OBJECT
        # ------------------------------------------

        steps = recipe.get("steps", [])

        if not isinstance(steps, list):
            continue

        steps = [
            str(step).strip()
            for step in steps
            if str(step).strip()
        ]

        if not steps:
            continue

        final_recipes.append({

            "name": name,

            "description": str(
                recipe.get("description", "")
            ),

            "minutes": minutes,

            "cost": round(cost),

            "calories": calories,

            "protein": protein,

            "carbs": carbs,

            "fat": fat,

            "ingredients": recipe_ingredients,

            "matched_ingredients": matched,

            "missing_ingredients": missing,

            "pantry_ingredients": pantry_ingredients,

            "coverage_percent": coverage,

            "steps": steps,

            "source": "Gemini AI"

        })

    if not final_recipes:
        raise ValueError(
            "No recipes passed the ingredient, time, budget "
            "and avoidance checks. Try changing your preferences."
        )

    return final_recipes


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "recipes" not in st.session_state:
    st.session_state.recipes = []

if "generation_source" not in st.session_state:
    st.session_state.generation_source = ""


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("## 🥬 RecipeGen AI")

    st.caption("Your intelligent kitchen companion")

    page = st.radio(
        "Navigate",
        [
            "Discover recipes",
            "Smart Pantry",
            "My cookbook",
            "About the project"
        ]
    )

    st.divider()

    st.markdown("### Your cooking profile")

    diet = st.selectbox(
        "Diet preference",
        [
            "No restriction",
            "Vegetarian",
            "Vegan",
            "Eggetarian",
            "High-protein"
        ]
    )

    cuisine = st.selectbox(
        "Cuisine preference",
        [
            "Any cuisine",
            "South Indian",
            "North Indian",
            "Indo-Chinese",
            "Italian",
            "Mediterranean"
        ]
    )

    st.caption(
        "Preferences are applied to every recommendation."
    )



# --------------------------------------------------
# DISCOVER RECIPES
# --------------------------------------------------

if page == "Discover recipes":

    st.markdown("""
    <div class="hero">
        <h1>What's in your kitchen?</h1>
        <p>
        Turn everyday ingredients into something extraordinary.
        Discover AI-generated recipes and reduce food waste.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🥕 Your available ingredients")

    ingredients = st.text_area(
        "Enter ingredients separated by commas",
        placeholder="e.g. mushroom, rice, onion, garlic",
        height=90,
        help="Enter the main ingredients first."
    )

    c1, c2 = st.columns(2)

    with c1:

        max_time = st.slider(
            "Maximum cooking time (minutes)",
            10,
            120,
            45
        )

        budget = st.slider(
            "Approximate budget (₹)",
            20,
            1000,
            200,
            step=10
        )

    with c2:

        servings = st.number_input(
            "Number of servings",
            min_value=1,
            max_value=10,
            value=2
        )

        avoid = st.text_input(
            "Ingredients to avoid (optional)",
            placeholder="e.g. peanuts"
        )

    if st.button(
        "✨ Generate my recipes",
        type="primary",
        use_container_width=True
    ):

        if not parse_ingredients(ingredients):

            st.warning("Please enter at least one ingredient.")

            st.session_state.recipes = []
            st.session_state.generation_source = ""

        else:

            with st.spinner(
                "🤖 Gemini AI is creating personalized recipes..."
            ):

                try:

                    st.session_state.recipes = generate_ai_recipes(
                        ingredients=ingredients,
                        diet=diet,
                        cuisine=cuisine,
                        max_time=max_time,
                        budget=budget,
                        servings=int(servings),
                        avoid_text=avoid
                    )

                    st.session_state.generation_source = "Gemini AI"

                except Exception as ai_error:

                    st.warning(
                        "AI generation was unavailable. "
                        "Trying the local recipe engine instead."
                    )

                    try:

                        st.session_state.recipes = generate_recipes(
                            ingredients,
                            diet=diet,
                            cuisine=cuisine,
                            max_time=max_time,
                            budget=budget,
                            servings=int(servings),
                            avoid_text=avoid,
                            limit=4
                        )

                        st.session_state.generation_source = (
                            "Local recipe engine"
                        )

                        st.caption(
                            f"AI fallback reason: {str(ai_error)[:250]}"
                        )

                    except Exception as local_error:

                        st.session_state.recipes = []
                        st.session_state.generation_source = ""

                        st.error(
                            f"Recipe generation failed: {local_error}"
                        )

    # --------------------------------------------------
    # DISPLAY GENERATED RECIPES
    # --------------------------------------------------

    if st.session_state.recipes:

        st.divider()

        st.markdown("## 🍽️ Your personalized recipes")

        if st.session_state.generation_source == "Gemini AI":

            st.success(
                "✨ Recipes dynamically generated by Gemini AI."
            )

        else:

            st.info(
                "Recipes supplied by the local recipe library."
            )

        for idx, recipe in enumerate(st.session_state.recipes):

            with st.container(border=True):

                st.caption(
                    f"RECIPE {idx + 1}  •  "
                    f"{recipe.get('coverage_percent', 0)}% "
                    f"ingredient coverage"
                )

                st.subheader(recipe["name"])

                st.write(recipe["description"])

                m1, m2, m3, m4 = st.columns(4)

                m1.metric(
                    "Cooking time",
                    f"{recipe['minutes']} min"
                )

                m2.metric(
                    "Estimated cost",
                    f"₹{recipe['cost']}"
                )

                m3.metric(
                    "Calories / serving",
                    f"{recipe['calories']} kcal"
                )

                m4.metric(
                    "Protein / serving",
                    f"{recipe['protein']} g"
                )

                st.markdown(
                    "**Ingredients used from your kitchen**"
                )

                st.write(
                    ", ".join(
                        recipe.get("matched_ingredients", [])
                    ) or "—"
                )

                st.markdown("**Complete ingredients list**")

                for item in recipe.get("ingredients", []):

                    st.write(f"• {item}")

                if recipe.get("missing_ingredients"):

                    st.markdown("**You may need to buy**")

                    for item in recipe["missing_ingredients"]:

                        st.write(f"□ {item}")

                else:

                    st.success(
                        "You have all listed non-pantry ingredients "
                        "for this recipe."
                    )

                left, right = st.columns(2)

                with left:

                    st.markdown("**Cooking method**")

                    for i, step in enumerate(recipe["steps"], 1):

                        st.write(f"**Step {i}.** {step}")

                with right:

                    st.markdown("**Approximate nutrition**")

                    st.write(
                        f"Carbohydrates: {recipe['carbs']} g  •  "
                        f"Fat: {recipe['fat']} g"
                    )

                    st.markdown("**Shopping list**")

                    if recipe.get("missing_ingredients"):

                        for item in recipe["missing_ingredients"]:

                            st.write(f"□ {item}")

                    else:

                        st.write("No listed ingredients missing.")

                    st.caption(
                        "Nutrition and cost are AI-generated estimates, "
                        "not verified or medical values."
                    )

                b1, b2 = st.columns(2)

                with b1:

                    if st.button(
                        "♡ Save to my cookbook",
                        key=f"save_{idx}"
                    ):

                        save_favorite(recipe)

                        st.success("Saved to your cookbook.")

                with b2:

                    safe_filename = re.sub(
                        r"[^a-z0-9_-]",
                        "_",
                        recipe["name"].lower()
                    )

                    st.download_button(
                        "↓ Download recipe",
                        json.dumps(recipe, indent=2),
                        file_name=f"{safe_filename}.json",
                        mime="application/json",
                        key=f"download_{idx}"
                    )

    else:

        st.info(
            "Add your ingredients and select "
            "**Generate my recipes** to get started."
        )

    st.markdown(
        '<p class="small-note">'
        'RecipeGen AI combines generative AI with ingredient matching. '
        'Nutrition and cost are estimates.'
        '</p>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# SMART PANTRY
# --------------------------------------------------

elif page == "Smart Pantry":

    st.title("🥬 Smart Pantry Management")

    st.write(
        "Manage your kitchen ingredients, track expiry dates "
        "and reduce food waste."
    )

    st.divider()

    # ADD PANTRY INGREDIENT
    st.subheader("➕ Add an ingredient")

    with st.form("add_pantry_form"):

        col1, col2 = st.columns(2)

        with col1:

            ingredient = st.text_input(
                "Ingredient name",
                placeholder="e.g. Mushroom"
            )

            quantity = st.number_input(
                "Quantity",
                min_value=0.1,
                value=1.0,
                step=0.5
            )

        with col2:

            unit = st.selectbox(
                "Unit",
                ["kg", "g", "litre", "ml", "pieces", "packets"]
            )

            expiry_date = st.date_input(
                "Expiry date",
                value=date.today()
            )

        submitted = st.form_submit_button(
            "Add to my pantry",
            type="primary",
            use_container_width=True
        )

        if submitted:

            if not ingredient.strip():

                st.error("Please enter an ingredient name.")

            elif expiry_date < date.today():

                st.error("Expiry date cannot be in the past.")

            else:

                add_pantry_item(
                    ingredient,
                    quantity,
                    unit,
                    expiry_date.isoformat()
                )

                st.success(
                    f"{ingredient} added to your pantry!"
                )

                st.rerun()

    st.divider()

    # DISPLAY PANTRY
    st.subheader("📦 My kitchen inventory")

    pantry_items = get_pantry_items()

    if not pantry_items:

        st.info(
            "Your pantry is empty. Add your first ingredient above!"
        )

    else:

        today = date.today()

        expired_count = 0
        expiring_count = 0

        for item in pantry_items:

            expiry = date.fromisoformat(item["expiry_date"])
            days_left = (expiry - today).days

            if days_left < 0:
                expired_count += 1

            elif days_left <= 7:
                expiring_count += 1

        c1, c2, c3 = st.columns(3)

        c1.metric("Total ingredients", len(pantry_items))
        c2.metric("Expiring within 7 days", expiring_count)
        c3.metric("Expired items", expired_count)

        st.divider()

        for item in pantry_items:

            expiry = date.fromisoformat(item["expiry_date"])
            days_left = (expiry - today).days

            with st.container(border=True):

                col1, col2 = st.columns([3, 1])

                with col1:

                    st.markdown(
                        f"### {item['ingredient'].title()}"
                    )

                    st.write(
                        f"Quantity: {item['quantity']} "
                        f"{item['unit']}"
                    )

                    st.write(
                        f"Expiry date: {expiry.strftime('%d %b %Y')}"
                    )

                    if days_left < 0:

                        st.error(
                            f"Expired {abs(days_left)} day(s) ago"
                        )

                    elif days_left == 0:

                        st.warning("Expires today!")

                    elif days_left <= 7:

                        st.warning(
                            f"Expires in {days_left} day(s)"
                        )

                    else:

                        st.success(
                            f"{days_left} days remaining"
                        )

                with col2:

                    if st.button(
                        "🗑️ Delete",
                        key=f"pantry_delete_{item['id']}"
                    ):

                        delete_pantry_item(item["id"])
                        st.rerun()

# --------------------------------------------------
# MY COOKBOOK
# --------------------------------------------------

elif page == "My cookbook":

    st.title("♡ My cookbook")

    favorites = get_favorites()

    if not favorites:

        st.info("You haven't saved any recipes yet.")

    for i, recipe in enumerate(favorites):

        with st.container(border=True):

            st.subheader(recipe["name"])

            st.write(recipe["description"])

            st.caption(
                f"{recipe['minutes']} minutes • "
                f"Approx. ₹{recipe['cost']}"
            )

            a, b = st.columns(2)

            with a:

                safe_filename = re.sub(
                    r"[^a-z0-9_-]",
                    "_",
                    recipe["name"].lower()
                )

                st.download_button(
                    "Download",
                    json.dumps(recipe, indent=2),
                    file_name=f"{safe_filename}.json",
                    mime="application/json",
                    key=f"fav_dl_{i}"
                )

            with b:

                if st.button(
                    "Remove",
                    key=f"fav_rm_{i}"
                ):

                    delete_favorite(recipe["name"])

                    st.rerun()


# --------------------------------------------------
# ABOUT PROJECT
# --------------------------------------------------

else:

    st.title("About RecipeGen AI")

    st.write(
        "RecipeGen AI is an intelligent personalized recipe "
        "generation system designed to reduce household food waste "
        "by helping users prepare meals with ingredients they "
        "already have."
    )

    st.markdown("""
    **Implemented features**

    - Gemini AI-powered dynamic recipe generation
    - Ingredient-aware recipe recommendations
    - Dietary and cuisine preferences
    - Cooking-time and budget constraints
    - Ingredient avoidance checks
    - Pantry staple recognition
    - Missing-ingredient shopping lists
    - Approximate nutrition information
    - SQLite cookbook and JSON downloads
    - Local recipe engine fallback when AI is unavailable

    **Future development**

    - Image-based ingredient recognition
    - Verified nutrition database integration
    - Personalized weekly meal planning
    - Food-waste reduction analytics
    - User accounts and recipe history
    """)

    st.info(
        "RecipeGen AI uses Gemini for recipe generation. "
        "Nutrition and cost values are estimates and should be "
        "independently verified."
    )
