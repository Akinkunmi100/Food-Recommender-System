"""Shared enums used across models."""

import enum


class Region(str, enum.Enum):
    YORUBA = "yoruba"
    IGBO = "igbo"
    HAUSA_FULANI = "hausa_fulani"
    EFIK_DELTA = "efik_delta"
    MIDDLE_BELT = "middle_belt"
    DIASPORA_ADAPTED = "diaspora_adapted"


class MealTiming(str, enum.Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"
    STREET_FOOD = "street_food"


class CookingMethod(str, enum.Enum):
    BOILED = "boiled"
    FRIED = "fried"
    GRILLED = "grilled"
    STEAMED = "steamed"
    FERMENTED = "fermented"
    ROASTED = "roasted"
    BAKED = "baked"


class DishCategory(str, enum.Enum):
    SOUP = "soup"
    STEW = "stew"
    RICE_DISH = "rice_dish"
    SWALLOW = "swallow"
    PORRIDGE = "porridge"
    PROTEIN = "protein"
    SNACK = "snack"
    DRINK = "drink"
    SIDE = "side"


class TrendStatus(str, enum.Enum):
    VIRAL = "viral"
    RISING = "rising"
    CLASSIC = "classic"
    SEASONAL = "seasonal"
    EVERGREEN = "evergreen"


class Difficulty(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    ADVANCED = "advanced"


class IngredientCategory(str, enum.Enum):
    PROTEIN = "protein"
    VEGETABLE = "vegetable"
    GRAIN = "grain"
    SPICE = "spice"
    OIL = "oil"
    DAIRY = "dairy"
    OTHER = "other"


class InteractionType(str, enum.Enum):
    VIEWED = "viewed"
    SAVED = "saved"
    COOKED = "cooked"
    RATED = "rated"
    SKIPPED = "skipped"


class InteractionSource(str, enum.Enum):
    RECOMMENDATION = "recommendation"
    SEARCH = "search"
    KITCHEN_MATCH = "kitchen_match"
    TREND = "trend"
    WHATSAPP = "whatsapp"
    BROWSE = "browse"


class HealthGoal(str, enum.Enum):
    EAT_HEALTHIER = "eat_healthier"
    LOSE_WEIGHT = "lose_weight"
    MANAGE_CONDITION = "manage_condition"
    GAIN_MUSCLE = "gain_muscle"
    EXPLORE = "explore"


class MedicalCondition(str, enum.Enum):
    DIABETES = "diabetes"
    HYPERTENSION = "hypertension"
    HIGH_CHOLESTEROL = "high_cholesterol"
    OBESITY = "obesity"


class NoveltyGradient(str, enum.Enum):
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    ADVENTUROUS = "adventurous"


class VarietyRank(str, enum.Enum):
    CREATURE_OF_HABIT = "creature_of_habit"
    STEADY_EATER = "steady_eater"
    CURIOUS_COOK = "curious_cook"
    FOOD_EXPLORER = "food_explorer"
    CULINARY_ADVENTURER = "culinary_adventurer"


class RepetitionFlagType(str, enum.Enum):
    DISH_REPEATED = "dish_repeated"
    CATEGORY_REPEATED = "category_repeated"
    METHOD_REPEATED = "method_repeated"
    REGION_REPEATED = "region_repeated"
    INGREDIENT_FATIGUE = "ingredient_fatigue"
    FLAVOR_MONOTONY = "flavor_monotony"
    NUTRITIONAL_GAP = "nutritional_gap"


class EquivalenceConfidence(str, enum.Enum):
    STRONG = "strong"
    MODERATE = "moderate"
    LOOSE = "loose"


class AllergenFlag(str, enum.Enum):
    NUTS = "nuts"
    SHELLFISH = "shellfish"
    GLUTEN = "gluten"
    DAIRY = "dairy"
    SOY = "soy"
    EGGS = "eggs"
