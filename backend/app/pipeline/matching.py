"""Product matching across platforms.

The same item is named differently on each app, e.g.
  Blinkit: "Amul Taaza Toned Fresh Milk 500 ml"
  Zepto:   "Amul Taaza Toned Milk (500ml)"
We normalise the size (500 ml -> 500ml, 1 L -> 1l), drop filler words, and build a
key from brand + sorted name tokens + size. Listings with the same key are the same
product. If no exact key exists, a fuzzy match (same brand and size, similar name)
is used as a fallback.
"""
import re
from difflib import SequenceMatcher

UNIT_ALIASES = {
    "ml": "ml", "millilitre": "ml", "milliliter": "ml",
    "l": "l", "ltr": "l", "litre": "l", "liter": "l", "lt": "l",
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kgs": "kg", "kilogram": "kg",
    "pc": "pc", "pcs": "pc", "piece": "pc", "pieces": "pc",
}
FILLER = {"fresh", "pack", "pouch", "of", "the", "and", "&", "new", "combo", "a"}
SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(" + "|".join(sorted(UNIT_ALIASES, key=len, reverse=True)) + r")\b", re.I)


def extract_size(text: str) -> str:
    match = SIZE_RE.search(text)
    if not match:
        return ""
    number, unit = match.groups()
    unit = UNIT_ALIASES[unit.lower()]
    value = float(number)
    # Express 1000ml as 1l and 1000g as 1kg so different units still match.
    if unit == "ml" and value >= 1000:
        value, unit = value / 1000, "l"
    if unit == "g" and value >= 1000:
        value, unit = value / 1000, "kg"
    number = f"{value:g}"
    return f"{number}{unit}"


def name_tokens(text: str) -> list[str]:
    text = SIZE_RE.sub(" ", text.lower())
    words = re.findall(r"[a-z0-9]+", text)
    return [w for w in words if w not in FILLER]


def match_key(name: str, brand: str = "") -> str:
    brand_tokens = name_tokens(brand) if brand else []
    tokens = sorted(set(name_tokens(name)) - set(brand_tokens))
    return "|".join([" ".join(brand_tokens), " ".join(tokens), extract_size(name)])


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, " ".join(sorted(name_tokens(a))), " ".join(sorted(name_tokens(b)))).ratio()


def find_fuzzy_match(key: str, name: str, candidates: dict[str, str], threshold: float = 0.6) -> str | None:
    """candidates: match_key -> product name. Same brand and size are required."""
    brand, _, size = key.split("|")
    best_key, best_score = None, threshold
    for other_key, other_name in candidates.items():
        other_brand, _, other_size = other_key.split("|")
        if other_brand != brand or other_size != size:
            continue
        score = similarity(name, other_name)
        if score > best_score:
            best_key, best_score = other_key, score
    return best_key
