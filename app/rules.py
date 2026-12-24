"""Safety and business rules in plain code. The LLM cannot override these."""
from datetime import datetime
from math import asin, cos, radians, sin, sqrt
from zoneinfo import ZoneInfo

CITY_CENTRE = {
    "Bengaluru": (12.9716, 77.5946), "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090), "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707), "Pune": (18.5204, 73.8567),
}
SPEED_KMPH = 20  # our assumption, mention it in the README

ALIASES = {"milk": "dairy", "lactose": "dairy", "wheat": "gluten", "prawn": "shellfish",
           "soya": "soy", "cashew": "tree_nut", "almond": "tree_nut", "nut": "tree_nut"}

def clean_allergen(a: str) -> str:
    a = a.strip().lower().replace(" ", "_").replace("-", "_")
    a = a[:-1] if a.endswith("s") else a  # "tree nuts" -> "tree_nut"
    return ALIASES.get(a, a)

def block_reason(dish: dict, profile: dict):
    """Return why this user must not get this dish, or None if it is safe."""
    hit = set(dish["allergens"]) & {clean_allergen(a) for a in profile["allergens"]}
    if hit:
        return "contains " + ", ".join(sorted(hit))
    diet, kind = profile["diet"], dish["veg_type"]
    ok = {
        "veg": kind == "veg",
        "jain": kind == "veg" and dish["jain_friendly"],
        "eggetarian": kind in ("veg", "egg"),
        "nonveg": True,
    }.get(diet, False)  # unknown diet: block, never guess
    return None if ok else f"not allowed for {diet} diet"

def is_open(restaurant: dict, now: datetime | None = None) -> bool:
    if not restaurant["is_open"]:
        return False
    now = now or datetime.now(ZoneInfo("Asia/Kolkata"))
    start, end = restaurant["open_hours"].split("-")
    t = now.strftime("%H:%M")
    if start <= end:
        return start <= t < end
    return t >= start or t < end  # crosses midnight, e.g. 18:00-02:00

def eta_minutes(prep: int, restaurant: dict, lat: float, lng: float) -> int:
    a, b, c, d = map(radians, (restaurant["lat"], restaurant["lng"], lat, lng))
    h = sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2
    km = 2 * 6371 * asin(sqrt(h))
    return prep + round(km / SPEED_KMPH * 60)
