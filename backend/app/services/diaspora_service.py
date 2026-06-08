"""
Diaspora substitution engine.

Maps Nigerian ingredients → supermarket alternatives in UK/US/Canada.
Includes "Where to Buy" African grocery directory.
"""

from typing import Dict, List, Optional


# ─── Substitution Database ───────────────────────────────

SUBSTITUTIONS: Dict[str, Dict[str, List[str]]] = {
    # Leafy vegetables
    "ugu": {
        "UK": ["spinach", "kale"],
        "US": ["spinach", "collard greens"],
        "CA": ["spinach", "Swiss chard"],
        "notes": "Ugu (fluted pumpkin leaves) is mildest of the three — spinach is closest.",
    },
    "ewedu": {
        "UK": ["frozen jute leaves (Asian stores)", "okra (for sliminess)"],
        "US": ["molokhia (Middle Eastern stores)", "frozen jute leaves"],
        "CA": ["frozen jute leaves (Asian stores)"],
        "notes": "Nothing fully replicates ewedu's mucilage. Molokhia is the closest.",
    },
    "bitter_leaf": {
        "UK": ["radicchio (for bitterness)", "dandelion greens"],
        "US": ["dandelion greens", "broccoli rabe"],
        "CA": ["dandelion greens", "endive"],
        "notes": "Wash several times to reduce bitterness, just like bitter leaf.",
    },
    "waterleaf": {
        "UK": ["baby spinach"],
        "US": ["baby spinach", "purslane"],
        "CA": ["baby spinach"],
        "notes": "Waterleaf cooks down fast — use double the spinach quantity.",
    },
    "scent_leaf": {
        "UK": ["Thai basil", "Italian basil"],
        "US": ["Thai basil"],
        "CA": ["Thai basil", "Italian basil"],
        "notes": "Nigerian scent leaf (nchanwu/efirin) has a stronger aroma than Italian basil.",
    },

    # Proteins
    "stockfish": {
        "UK": ["dried cod (Bacalhau at Portuguese stores)"],
        "US": ["dried cod", "salt cod"],
        "CA": ["dried cod"],
        "notes": "Soak dried cod for 24-48 hours. Not the same but gives similar umami depth.",
    },
    "crayfish": {
        "UK": ["dried shrimp (Asian stores)"],
        "US": ["dried shrimp", "shrimp powder"],
        "CA": ["dried shrimp (Asian stores)"],
        "notes": "Nigerian crayfish is ground — use a blender on dried shrimp.",
    },
    "dawadawa": {
        "UK": ["miso paste (for umami)", "fermented bean paste"],
        "US": ["miso paste", "soy sauce (small amount)"],
        "CA": ["miso paste"],
        "notes": "Dawadawa (locust beans) adds deep umami. Miso is the best Western substitute.",
    },
    "ponmo": {
        "UK": ["No direct substitute — beef skin at halal butchers"],
        "US": ["Chicharrones (pork rinds) for texture"],
        "CA": ["No direct substitute"],
        "notes": "Ponmo (cowhide) is unique. Ask African butchers for pre-processed cowhide.",
    },

    # Oils & starches
    "palm_oil": {
        "UK": ["African stores widely stock this", "red palm oil at health stores"],
        "US": ["Whole Foods (Nutiva brand)", "African stores"],
        "CA": ["African stores", "Amazon.ca"],
        "notes": "There is no real substitute for palm oil's color and flavor. Must source directly.",
    },
    "cassava_flour": {
        "UK": ["Plantain flour", "Tesco World Foods aisle"],
        "US": ["Bob's Red Mill cassava flour", "HEB (Texas)"],
        "CA": ["T&T Supermarket", "Amazon.ca"],
        "notes": "For swallow: fufu flour works. For baking: cassava flour from Bob's Red Mill.",
    },
    "garri": {
        "UK": ["African stores in Peckham, Brixton, Tottenham"],
        "US": ["African stores", "Amazon"],
        "CA": ["African stores in Toronto, Calgary"],
        "notes": "No substitute — garri is unique. Must buy from African stores or online.",
    },

    # Peppers & spices
    "scotch_bonnet": {
        "UK": ["Tesco, Sainsbury's (widely available)"],
        "US": ["Habanero peppers (very close)"],
        "CA": ["Habanero peppers", "some supermarkets stock scotch bonnet"],
        "notes": "Habanero is 90% similar. Scotch bonnet has a fruitier undertone.",
    },
    "tatashe": {
        "UK": ["Red bell pepper + a little paprika"],
        "US": ["Red bell pepper + paprika"],
        "CA": ["Red bell pepper + smoked paprika"],
        "notes": "Tatashe is a Nigerian large red pepper. Bell pepper + paprika approximates it.",
    },
    "cameroon_pepper": {
        "UK": ["Cayenne pepper"],
        "US": ["Cayenne pepper", "crushed red pepper"],
        "CA": ["Cayenne pepper"],
        "notes": "Cameroon pepper (shombo) is a specific dried chilli. Cayenne is closest.",
    },
    "ehuru": {
        "UK": ["Nutmeg (smaller amount)"],
        "US": ["Nutmeg + small amount of allspice"],
        "CA": ["Nutmeg"],
        "notes": "Ehuru (calabash nutmeg) has a more complex flavor than regular nutmeg.",
    },
    "uziza": {
        "UK": ["Black pepper + cubeb pepper"],
        "US": ["Sichuan peppercorn + black pepper"],
        "CA": ["Black pepper + cubeb pepper"],
        "notes": "Uziza seeds have a numbing spiciness similar to Sichuan pepper.",
    },
}

# ─── African Grocery Directory ───────────────────────────

AFRICAN_STORES: Dict[str, List[Dict[str, str]]] = {
    "UK": [
        {"name": "African Food Store (Peckham)", "city": "London", "area": "SE15", "type": "physical"},
        {"name": "Nourish African Market", "city": "Manchester", "type": "physical"},
        {"name": "JollofBox.co.uk", "city": "Online", "type": "online", "url": "https://jollofbox.co.uk"},
        {"name": "Ibile Foods", "city": "Online", "type": "online", "url": "https://ibilefoods.co.uk"},
    ],
    "US": [
        {"name": "H Mart (African section)", "city": "Multiple cities", "type": "physical"},
        {"name": "My Sasun", "city": "Online", "type": "online", "url": "https://mysasun.com"},
        {"name": "AfroFood.com", "city": "Online", "type": "online", "url": "https://afrofood.com"},
    ],
    "CA": [
        {"name": "African Palace Market", "city": "Toronto", "type": "physical"},
        {"name": "T&T Supermarket", "city": "Multiple cities", "type": "physical"},
        {"name": "AfricanFoodStore.ca", "city": "Online", "type": "online"},
    ],
}


def get_substitutions(
    ingredient: str,
    country: str = "UK",
) -> Optional[Dict]:
    """Get substitution suggestions for a Nigerian ingredient."""
    normalized = ingredient.lower().replace(" ", "_").replace("-", "_")

    sub = SUBSTITUTIONS.get(normalized)
    if not sub:
        # Try partial match
        for key, val in SUBSTITUTIONS.items():
            if normalized in key or key in normalized:
                sub = val
                break

    if not sub:
        return None

    return {
        "original": ingredient,
        "substitutes": sub.get(country, sub.get("UK", [])),
        "notes": sub.get("notes", ""),
        "available_countries": [k for k in sub.keys() if k != "notes"],
    }


def get_all_substitutions(
    ingredients: List[str],
    country: str = "UK",
) -> Dict:
    """Get substitutions for a list of ingredients."""
    found = []
    not_found = []

    for ing in ingredients:
        sub = get_substitutions(ing, country)
        if sub:
            found.append(sub)
        else:
            not_found.append(ing)

    return {
        "substitutions": found,
        "no_substitute_needed": not_found,
        "stores": AFRICAN_STORES.get(country, []),
    }


def get_stores_by_country(country: str) -> List[Dict[str, str]]:
    """Get African grocery stores for a specific country."""
    return AFRICAN_STORES.get(country, [])
