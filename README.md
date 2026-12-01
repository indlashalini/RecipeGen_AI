# RecipeGen AI — Fixed Prototype

## Run on Windows PowerShell

Open PowerShell in the folder containing `app.py`, then run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL shown in the terminal, usually `http://localhost:8501`.

If `streamlit` is not recognized, keep using `python -m streamlit`; this avoids depending on the Windows PATH.

## What changed in this version

- Ingredient-aware matching ranks recipes by core ingredient overlap.
- Mushroom recipes are prioritized whenever mushroom is entered.
- A recipe must match at least one core ingredient.
- Available ingredients used by each recipe are displayed explicitly.
- The recipe engine is local and deterministic; it makes no network/API call during generation.
- A small curated recipe library includes mushroom rice, mushroom pepper fry, mushroom pulao and mushroom masala.

## Test case

Enter:

`mushroom, rice, onion, garlic`

Expected top recommendations include:
1. Garlic Mushroom Rice
2. Mushroom Vegetable Pulao
3. Mushroom Pepper Fry / Mushroom Masala (depending on selected filters)

The recipe cards should explicitly show mushroom in the matched ingredients.

## Important academic note

This is an improved working prototype, not a finished generative-AI implementation. The current recommendation engine is rule-based. Gemini integration, image-based ingredient recognition, verified nutrition data, authentication and deployment can be added as later capstone milestones. Nutrition and price values are estimates for demonstration only.
