
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from recipe_engine import generate_recipes


def test_mushroom_is_not_ignored():
    recipes = generate_recipes(
        "mushroom, rice, onion, garlic",
        max_time=60,
        budget=500
    )
    assert recipes

    assert any(
        "mushroom" in recipe["name"].lower()
        for recipe in recipes
    )


def test_recipes_are_generated():
    recipes = generate_recipes(
        "rice, tomato, garlic",
        max_time=60,
        budget=500
    )
    assert len(recipes) > 0


def test_avoided_ingredient_is_excluded():
    recipes = generate_recipes(
        "mushroom, rice, onion, garlic",
        max_time=60,
        budget=500,
        avoid_text="mushroom"
    )

    for recipe in recipes:
        assert "mushroom" not in recipe["name"].lower()


def test_empty_ingredients():
    recipes = generate_recipes(
        "",
        max_time=60,
        budget=500
    )
    assert recipes == []


if __name__ == "__main__":
    test_mushroom_is_not_ignored()
    test_recipes_are_generated()
    test_avoided_ingredient_is_excluded()
    test_empty_ingredients()

    print("All 4 recipe engine tests passed!")
