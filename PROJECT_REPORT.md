# RecipeGen AI — Project Report (Prototype)

## Abstract
RecipeGen AI is a student project prototype that recommends practical recipes from ingredients a user already has. It aims to reduce food waste and simplify everyday meal planning.

## Problem statement
People often have ingredients at home but lack ideas for combining them. Generic recipe suggestions may ignore important ingredients, leading to irrelevant recommendations and unnecessary food purchases.

## Objectives
1. Accept a list of available ingredients.
2. Rank recipes by overlap with the user's core ingredients.
3. Apply diet, cuisine, time and budget filters.
4. Show cooking steps and missing ingredients.
5. Allow users to save and download recipes.

## Methodology
The current version uses a curated recipe catalogue and deterministic scoring. It normalizes ingredient names, calculates overlap with core recipe ingredients, rewards matches for distinctive ingredients such as mushroom, applies user filters and sorts the results by score.

## Testing
Test input: mushroom, rice, onion, garlic.
Expected behavior: mushroom-based recipes appear near the top and mushroom is explicitly listed among the ingredients used from the user's kitchen.

## Limitations
The current version is not connected to a generative AI API. Nutrition and cost values are illustrative estimates. Recipe coverage is limited to the included catalogue.

## Future scope
Gemini-powered generation, image recognition, allergy-aware ingredient validation, verified nutrition data, user accounts, meal planning and cloud deployment.
