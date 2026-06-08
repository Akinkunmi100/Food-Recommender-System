"""
LLM-powered food intelligence services.

Uses the multi-provider LLM service for:
  1. Recipe instruction generation
  2. Ingredient parsing from natural language
  3. "Same Soul, Different Dish" anti-repetition narration
  4. Nigerian ↔ International equivalence comparison generation
  5. Medical disclaimer generation
"""

from typing import Dict, List, Optional, Any

from app.services.llm_service import llm_generate, llm_generate_json


# ─── 1. RECIPE GENERATION ───────────────────────────────

async def generate_recipe_instructions(
    dish_name: str,
    region: str,
    ingredients: List[str],
    difficulty: str = "medium",
    servings: int = 4,
) -> Dict[str, Any]:
    """Generate step-by-step cooking instructions for a Nigerian dish."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a Nigerian culinary expert. Generate detailed, authentic "
                "cooking instructions for traditional Nigerian dishes. Include "
                "prep tips specific to Nigerian cooking methods. "
                "Respond in JSON: {\"prep_time\": int, \"cook_time\": int, "
                "\"steps\": [{\"step\": int, \"instruction\": str, \"tip\": str|null}], "
                "\"chef_notes\": str}"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Generate cooking instructions for {dish_name} ({region} cuisine).\n"
                f"Key ingredients: {', '.join(ingredients)}\n"
                f"Difficulty: {difficulty}\n"
                f"Servings: {servings}"
            ),
        },
    ]
    result = await llm_generate_json(messages, temperature=0.5, max_tokens=1500)
    return result.get("parsed") or {"steps": [], "error": "Could not generate recipe"}


# ─── 2. INGREDIENT PARSING ──────────────────────────────

async def parse_ingredients_from_text(
    text: str,
    language_hint: str = "en",
) -> Dict[str, Any]:
    """
    Parse natural language into structured ingredient list.

    Handles Nigerian English, Pidgin, and local names:
      "I have tatashe, stockfish, palm oil, and some ugu"
      → [{name: "tatashe", canonical: "red bell pepper"}, ...]
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are a Nigerian food ingredient expert. Parse the user's text "
                "into a structured ingredient list. Map Nigerian/local names to "
                "canonical English names. Handle Pidgin, Yoruba, Igbo, and Hausa names. "
                "Respond in JSON: {\"ingredients\": [{\"original\": str, "
                "\"canonical_name\": str, \"category\": str, \"nigerian_name\": str|null}], "
                "\"unrecognized\": [str]}"
            ),
        },
        {
            "role": "user",
            "content": f"Parse these ingredients (language: {language_hint}):\n\"{text}\"",
        },
    ]
    result = await llm_generate_json(messages, temperature=0.2, max_tokens=800)
    return result.get("parsed") or {"ingredients": [], "unrecognized": [text]}


# ─── 3. ANTI-REPETITION NARRATION ────────────────────────

async def generate_same_soul_suggestion(
    repeated_dish: str,
    repeated_count: int,
    alternative_dish: str,
    alternative_region: str,
    shared_flavors: List[str],
) -> str:
    """
    Generate "Same Soul, Different Dish" narration.

    Example: "You've had Jollof Rice 3x this week. Try Thieboudienne —
    it's a Senegalese cousin with the same tomato-rice soul but
    a smoky fish twist you'll love."
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are a warm, encouraging Nigerian food guide. Generate a short, "
                "friendly message suggesting a new dish as an alternative to one "
                "the user has been eating too often. Use 'Same Soul, Different Dish' framing. "
                "Keep it under 50 words. Be culturally respectful and enthusiastic."
            ),
        },
        {
            "role": "user",
            "content": (
                f"The user has eaten {repeated_dish} {repeated_count} times this week.\n"
                f"Suggest: {alternative_dish} ({alternative_region} cuisine)\n"
                f"Shared flavors: {', '.join(shared_flavors)}\n"
                f"Write a warm nudge message."
            ),
        },
    ]
    result = await llm_generate(messages, temperature=0.8, max_tokens=100)
    return result["text"]


# ─── 4. EQUIVALENCE COMPARISON ───────────────────────────

async def generate_equivalence_comparison(
    nigerian_dish: str,
    international_dish: str,
    international_cuisine: str,
    nigerian_nutrients: Optional[Dict] = None,
    international_nutrients: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Generate a detailed Nigerian ↔ International dish comparison."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a culinary anthropologist specializing in Nigerian food "
                "and international cuisine. Generate a respectful, nuanced comparison "
                "between a Nigerian and international dish. Use 'Think of it like…' "
                "framing, never 'This is the same as…'. "
                "Respond in JSON: {\"similarity_narrative\": str, "
                "\"key_differences\": [str], \"cultural_context\": str, "
                "\"cooking_method_comparison\": str, \"confidence\": \"strong\"|\"moderate\"|\"loose\"}"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Compare: {nigerian_dish} (Nigerian) ↔ {international_dish} ({international_cuisine})\n"
                + (f"Nigerian nutrition: {nigerian_nutrients}\n" if nigerian_nutrients else "")
                + (f"International nutrition: {international_nutrients}" if international_nutrients else "")
            ),
        },
    ]
    result = await llm_generate_json(messages, temperature=0.5, max_tokens=600)
    return result.get("parsed") or {"similarity_narrative": "", "error": "Generation failed"}


# ─── 5. MEDICAL DISCLAIMER ──────────────────────────────

async def generate_medical_disclaimer(
    dish_name: str,
    medical_conditions: List[str],
    nutritional_concerns: Dict[str, float],
) -> str:
    """Generate a contextual, condition-specific medical disclaimer."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a medical nutrition advisor. Generate a brief, specific "
                "disclaimer for a dish based on the user's medical conditions. "
                "Be factual and concise (under 40 words). Don't scare the user — "
                "inform them. Always end with 'Consult your healthcare provider.'"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Dish: {dish_name}\n"
                f"User conditions: {', '.join(medical_conditions)}\n"
                f"Nutritional concerns: {nutritional_concerns}"
            ),
        },
    ]
    result = await llm_generate(messages, temperature=0.3, max_tokens=80)
    return result["text"]


# ─── 6. MEAL PLAN NARRATION ─────────────────────────────

async def generate_meal_plan_summary(
    plan_dishes: List[Dict[str, str]],
    variety_score: int,
    health_goal: str,
) -> str:
    """Generate a friendly summary of a weekly meal plan."""
    dish_list = "\n".join(
        f"- {d['day']} {d['slot']}: {d['dish_name']}" for d in plan_dishes
    )
    messages = [
        {
            "role": "system",
            "content": (
                "You are a warm Nigerian food coach. Summarize a weekly meal plan "
                "in 2-3 sentences. Highlight variety, nutritional balance, and "
                "any fun discoveries. Be encouraging."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Weekly meal plan:\n{dish_list}\n\n"
                f"Variety Score: {variety_score}/100\n"
                f"Health goal: {health_goal}"
            ),
        },
    ]
    result = await llm_generate(messages, temperature=0.8, max_tokens=150)
    return result["text"]
