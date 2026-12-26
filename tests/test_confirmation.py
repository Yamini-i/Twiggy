"""Confirmation id and user isolation, on an in-memory database."""
import mongomock
import pytest
from app import rules, service

DISH = {"_id": "D1", "restaurant_id": "R1", "name": "Idli", "price": 100,
        "allergens": [], "veg_type": "veg", "jain_friendly": True}

def user(uid, budget=500):
    return {"_id": uid, "profile": {"city": "Pune", "diet": "veg", "allergens": [], "budget": budget}}

@pytest.fixture(autouse=True)
def fake_db(monkeypatch):
    db = mongomock.MongoClient().test
    db.restaurants.insert_one({"_id": "R1", "name": "Cafe", "city": "Pune"})
    db.dishes.insert_one(dict(DISH))
    monkeypatch.setattr(service, "db", db)
    monkeypatch.setattr(rules, "is_open", lambda shop, now=None: True)
    return db

def preview(u, qty=1):
    service.add_to_cart(u, "D1", qty)
    return service.preview_order(u)["confirmation_id"]

def rejected(*args):
    with pytest.raises(service.RuleError):
        service.place_order(*args)

def test_made_up_id_fails():
    service.add_to_cart(user(1), "D1")
    rejected(user(1), "made-up")

def test_id_works_only_once():
    cid = preview(user(1))
    assert service.place_order(user(1), cid)["status"] == "PLACED"
    service.add_to_cart(user(1), "D1")
    rejected(user(1), cid)

def test_expired_id_fails(fake_db):
    cid = preview(user(1))
    fake_db.confirmations.update_one({"_id": cid}, {"$set": {"expires": 0}})
    rejected(user(1), cid)

def test_changed_cart_fails():
    cid = preview(user(1))
    service.add_to_cart(user(1), "D1")
    rejected(user(1), cid)

def test_over_budget_needs_extra_yes():
    u = user(1, budget=50)
    cid = preview(u)
    rejected(u, cid)
    assert service.place_order(u, cid, True)["status"] == "PLACED"

def test_users_cannot_touch_each_others_orders():
    cid = preview(user(1))
    service.add_to_cart(user(2), "D1")
    rejected(user(2), cid)
    order = service.place_order(user(1), cid)["order_id"]
    for action in (service.track_order, service.cancel_order):
        with pytest.raises(service.RuleError):
            action(user(2), order)
