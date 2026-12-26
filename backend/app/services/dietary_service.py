"""Backend dietary and allergen safety enforcement.

Unknown ingredient/allergen/dietary metadata is NEVER treated as safe.
"""

from dataclasses import dataclass

from app.models.dish import Dish
from app.models.user import User

JAIN_FORBIDDEN_INGREDIENTS = {
    "onion",
    "onions",
    "shallot",
    "shallots",
    "spring onion",
    "scallion",
    "scallions",
    "garlic",
    "leek",
    "leeks",
    "chive",
    "chives",
    "potato",
    "potatoes",
    "aloo",
    "carrot",
    "carrots",
    "beetroot",
    "radish",
    "turnip",
    "ginger",
    "yam",
    "taro",
    "sweet potato",
    "root",
}

MEAT_SEAFOOD_KEYWORDS = {
    "chicken",
    "mutton",
    "lamb",
    "beef",
    "pork",
    "bacon",
    "ham",
    "sausage",
    "turkey",
    "duck",
    "fish",
    "salmon",
    "tuna",
    "prawn",
    "prawns",
    "shrimp",
    "crab",
    "lobster",
    "squid",
    "calamari",
    "seafood",
    "anchovy",
    "meat",
    "keema",
    "pepperoni",
}

EGG_KEYWORDS = {"egg", "eggs", "omelette", "omelet", "mayo", "mayonnaise"}

ALLERGEN_ALIASES: dict[str, set[str]] = {
    "peanut": {"peanut", "peanuts", "groundnut", "groundnuts"},
    "peanuts": {"peanut", "peanuts", "groundnut", "groundnuts"},
    "nut": {"nut", "nuts", "tree nut", "tree nuts", "almond", "almonds", "cashew", "cashews", "walnut", "pistachio", "hazelnut", "pecan"},
    "nuts": {"nut", "nuts", "tree nut", "tree nuts", "almond", "almonds", "cashew", "cashews", "walnut", "pistachio", "hazelnut", "pecan"},
    "tree_nuts": {"tree nut", "tree nuts", "almond", "almonds", "cashew", "cashews", "walnut", "pistachio", "hazelnut", "pecan"},
    "dairy": {"dairy", "milk", "cheese", "butter", "cream", "ghee", "paneer", "yogurt", "curd", "lactose", "whey", "casein"},
    "milk": {"dairy", "milk", "cheese", "butter", "cream", "ghee", "paneer", "yogurt", "curd", "lactose", "whey"},
    "gluten": {"gluten", "wheat", "flour", "maida", "barley", "rye", "bread", "pasta", "noodles", "semolina", "sooji", "atta"},
    "wheat": {"wheat", "gluten", "flour", "maida", "bread", "pasta", "noodles", "atta"},
    "soy": {"soy", "soya", "soybean", "soy sauce", "tofu", "edamame"},
    "egg": {"egg", "eggs", "mayonnaise", "mayo"},
    "eggs": {"egg", "eggs", "mayonnaise", "mayo"},
    "shellfish": {"shellfish", "prawn", "prawns", "shrimp", "crab", "lobster", "oyster", "mussel", "clam", "scallop"},
    "fish": {"fish", "salmon", "tuna", "cod", "mackerel", "sardine", "anchovy"},
    "sesame": {"sesame", "tahini", "til"},
}


@dataclass(frozen=True)
class SafetyEvaluation:
    is_safe: bool
    status: str  # "safe" | "unsafe" | "unverified"
    reasons: list[str]


def _normalize_terms(values: list[str] | None) -> list[str]:
    if not values:
        return []
    return [str(v).strip().lower() for v in values if v is not None and str(v).strip()]


def _expand_allergen(allergen: str) -> set[str]:
    key = allergen.strip().lower()
    terms = {key}
    terms.update(ALLERGEN_ALIASES.get(key, set()))
    return terms


def _contains_any_term(haystack_terms: list[str], needles: set[str]) -> str | None:
    for item in haystack_terms:
        for needle in needles:
            if needle == item or f" {needle} " in f" {item} " or item.startswith(f"{needle} ") or item.endswith(f" {needle}"):
                return item
            if len(needle) >= 4 and needle in item:
                return item
    return None


def evaluate_dish_safety(dish: Dish, user: User | None = None, diet_override: str | None = None, allergens_override: list[str] | None = None) -> SafetyEvaluation:
    """Strictly evaluate a dish against user diet and allergen restrictions."""
    diet = (diet_override or (user.diet if user else "nonveg") or "nonveg").strip().lower()
    user_allergens = _normalize_terms(allergens_override if allergens_override is not None else (user.allergens if user else []))

    reasons: list[str] = []
    unverified = False

    dish_diet = (dish.dietary_type or "").strip().lower() or None
    ingredients = _normalize_terms(dish.ingredients) if dish.ingredients is not None else None
    dish_allergens = _normalize_terms(dish.allergens) if dish.allergens is not None else None
    text_pool = [t for t in [dish.name.lower(), (dish.description or "").lower()] if t]
    combined_ingredients = (ingredients or []) + text_pool

    # 1. Dietary check
    if diet == "veg":
        if dish_diet in {"nonveg", "eggetarian", "egg"}:
            return SafetyEvaluation(False, "unsafe", [f"Excluded for vegetarian diet (dish type: {dish_diet})."])
        if dish_diet is None:
            if ingredients is None:
                unverified = True
                reasons.append("Dietary classification and ingredients are unknown; cannot verify vegetarian safety.")
            else:
                meat_hit = _contains_any_term(ingredients, MEAT_SEAFOOD_KEYWORDS | EGG_KEYWORDS)
                if meat_hit:
                    return SafetyEvaluation(False, "unsafe", [f"Contains non-vegetarian ingredient: {meat_hit}."])
    elif diet == "eggetarian":
        if dish_diet == "nonveg":
            return SafetyEvaluation(False, "unsafe", ["Excluded for eggetarian diet (contains meat/seafood)."])
        if dish_diet is None:
            if ingredients is None:
                unverified = True
                reasons.append("Dietary classification and ingredients are unknown; cannot verify eggetarian safety.")
            else:
                meat_hit = _contains_any_term(ingredients, MEAT_SEAFOOD_KEYWORDS)
                if meat_hit:
                    return SafetyEvaluation(False, "unsafe", [f"Contains meat/seafood ingredient: {meat_hit}."])
    elif diet == "jain":
        if dish_diet in {"nonveg", "eggetarian", "egg"}:
            return SafetyEvaluation(False, "unsafe", [f"Excluded for Jain diet (dish type: {dish_diet})."])
        if dish.is_jain_friendly is False:
            return SafetyEvaluation(False, "unsafe", ["Marked as not Jain-friendly."])
        if ingredients is not None:
            meat_hit = _contains_any_term(ingredients, MEAT_SEAFOOD_KEYWORDS | EGG_KEYWORDS)
            if meat_hit:
                return SafetyEvaluation(False, "unsafe", [f"Contains non-vegetarian ingredient forbidden for Jain diet: {meat_hit}."])
            jain_hit = _contains_any_term(ingredients, JAIN_FORBIDDEN_INGREDIENTS)
            if jain_hit:
                return SafetyEvaluation(False, "unsafe", [f"Contains Jain-restricted ingredient: {jain_hit}."])
        elif dish.is_jain_friendly is not True:
            unverified = True
            reasons.append("Ingredients are unknown; cannot verify dish is Jain-safe (onion/garlic/root vegetables).")
    elif diet == "nonveg":
        pass
    else:
        unverified = True
        reasons.append(f"Unrecognized diet setting '{diet}'.")

    # 2. Allergen check (applies to ALL diets including nonveg)
    if user_allergens:
        for allergen in user_allergens:
            terms = _expand_allergen(allergen)
            if dish_allergens is not None:
                hit = _contains_any_term(dish_allergens, terms)
                if hit:
                    return SafetyEvaluation(False, "unsafe", [f"Contains restricted allergen '{allergen}' (matched: {hit})."])
            if ingredients is not None:
                hit = _contains_any_term(ingredients, terms)
                if hit:
                    return SafetyEvaluation(False, "unsafe", [f"Ingredient list indicates restricted allergen '{allergen}' (matched: {hit})."])
            # Also check explicit dish name/description for known allergen keywords
            hit_text = _contains_any_term(text_pool, terms)
            if hit_text:
                return SafetyEvaluation(False, "unsafe", [f"Dish description/name indicates restricted allergen '{allergen}'."])

        # If BOTH allergens and ingredients are missing/unknown, never assume safe
        if dish_allergens is None and ingredients is None:
            unverified = True
            reasons.append(
                f"Allergen and ingredient data are missing; cannot verify dish is free of: {', '.join(user_allergens)}."
            )

    if unverified:
        return SafetyEvaluation(False, "unverified", reasons)
    return SafetyEvaluation(True, "safe", [])
