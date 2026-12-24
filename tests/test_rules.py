from datetime import datetime
from app import rules

DISH = {"allergens": ["peanut"], "veg_type": "veg", "jain_friendly": False}

def test_allergen_plural_is_blocked():
    assert rules.block_reason(DISH, {"diet": "veg", "allergens": ["Peanuts"]})

def test_jain_is_stricter_than_veg():
    assert rules.block_reason(DISH, {"diet": "jain", "allergens": []})
    assert rules.block_reason(DISH, {"diet": "veg", "allergens": []}) is None

def test_hours_cross_midnight():
    r = {"is_open": True, "open_hours": "18:00-02:00"}
    assert rules.is_open(r, datetime(2026, 12, 24, 1, 0))
    assert not rules.is_open(r, datetime(2026, 12, 24, 12, 0))
