"""Cart and order logic. The REST API uses it now and the MCP tools will reuse it."""
import secrets, time
from app import rules
from app.db import db

class RuleError(Exception):
    """A request that breaks a rule. The message is safe to show the user."""

# seconds after placing -> status (sped up so it can be demoed)
STEPS = [(0, "PLACED"), (60, "ACCEPTED"), (180, "PREPARING"),
         (360, "OUT_FOR_DELIVERY"), (600, "DELIVERED")]
CANCEL_BEFORE = 180  # only while PLACED or ACCEPTED

def status_at(seconds: float) -> str:
    return [name for start, name in STEPS if seconds >= start][-1]

def checked_dish(user, dish_id):
    """Every safety check for one dish. Used at add, preview and place."""
    dish = db.dishes.find_one({"_id": dish_id})
    if not dish:
        raise RuleError("Dish not found")
    shop = db.restaurants.find_one({"_id": dish["restaurant_id"]})
    if shop["city"] != user["profile"]["city"]:
        raise RuleError("That restaurant is not in your city")
    if not rules.is_open(shop):
        raise RuleError(f"{shop['name']} is closed")
    reason = rules.block_reason(dish, user["profile"])
    if reason:
        raise RuleError(f"{dish['name']}: {reason}")
    return dish, shop

def add_to_cart(user, dish_id, quantity=1):
    dish, shop = checked_dish(user, dish_id)
    cart = db.carts.find_one({"_id": user["_id"]}) or {"items": {}}
    if cart["items"] and cart["restaurant_id"] != shop["_id"]:
        raise RuleError("Cart has items from another restaurant. Remove them first")
    qty = cart["items"].get(dish_id, 0) + quantity  # negative quantity reduces
    if qty > 50:
        raise RuleError("Maximum 50 of one dish")
    if qty > 0:
        cart["items"][dish_id] = qty
    else:
        cart["items"].pop(dish_id, None)
    db.carts.replace_one({"_id": user["_id"]},
                         {"restaurant_id": shop["_id"], "items": cart["items"]}, upsert=True)
    return view_cart(user)

def view_cart(user):
    cart = db.carts.find_one({"_id": user["_id"]}) or {"items": {}}
    lines = []
    for dish_id, qty in cart["items"].items():
        d = db.dishes.find_one({"_id": dish_id})
        lines.append({"dish_id": dish_id, "name": d["name"], "price": d["price"],
                      "quantity": qty, "line_total": d["price"] * qty})
    return {"items": lines, "total": sum(x["line_total"] for x in lines)}

def checked_cart(user):
    cart = view_cart(user)
    if not cart["items"]:
        raise RuleError("Cart is empty")
    for line in cart["items"]:
        checked_dish(user, line["dish_id"])
    return cart

def preview_order(user):
    cart = checked_cart(user)
    over_budget = cart["total"] > user["profile"]["budget"]
    high_value = cart["total"] > 2000
    cid = secrets.token_urlsafe(16)
    db.confirmations.insert_one({"_id": cid, "user_id": user["_id"], "cart": cart,
                                 "expires": time.time() + 300, "used": False})
    return {**cart, "confirmation_id": cid, "expires_in_seconds": 300,
            "over_budget": over_budget, "needs_extra_confirmation": over_budget or high_value}

def place_order(user, confirmation_id, confirm_extra=False):
    valid = {"_id": confirmation_id, "user_id": user["_id"], "used": False,
             "expires": {"$gt": time.time()}}
    conf = db.confirmations.find_one(valid)
    if not conf:
        raise RuleError("Confirmation is invalid, expired or used. Preview again")
    cart = checked_cart(user)  # re-check: hours or profile may have changed
    if cart != conf["cart"]:
        raise RuleError("Cart changed since the preview. Preview again")
    total = cart["total"]
    if (total > 2000 or total > user["profile"]["budget"]) and not confirm_extra:
        raise RuleError(f"Total ₹{total} is above your limit. Ask the user to confirm again")
    # atomic: two parallel requests cannot both use the same id
    if not db.confirmations.find_one_and_update(valid, {"$set": {"used": True}}):
        raise RuleError("Confirmation already used")
    order_id = "O" + secrets.token_hex(6)
    db.orders.insert_one({"_id": order_id, "user_id": user["_id"], "cart": cart,
                          "created": time.time(), "cancelled": False})
    db.carts.delete_one({"_id": user["_id"]})
    return track_order(user, order_id)

def track_order(user, order_id):
    o = db.orders.find_one({"_id": order_id, "user_id": user["_id"]})  # own orders only
    if not o:
        raise RuleError("Order not found")
    status = "CANCELLED" if o["cancelled"] else status_at(time.time() - o["created"])
    return {"order_id": order_id, "status": status, **o["cart"]}

def cancel_order(user, order_id):
    done = db.orders.find_one_and_update(
        {"_id": order_id, "user_id": user["_id"], "cancelled": False,
         "created": {"$gt": time.time() - CANCEL_BEFORE}},
        {"$set": {"cancelled": True}})
    if not done:
        raise RuleError("Order not found, already cancelled or too late to cancel")
    return track_order(user, order_id)

def menu(user, restaurant_id):
    shop = db.restaurants.find_one({"_id": restaurant_id, "city": user["profile"]["city"]})
    if not shop:
        raise RuleError("Restaurant not found in your city")
    dishes = [{"dish_id": d["_id"], "name": d["name"], "price": d["price"]}
              for d in db.dishes.find({"restaurant_id": restaurant_id})
              if not rules.block_reason(d, user["profile"])]
    return {"restaurant": shop["name"], "open": rules.is_open(shop), "dishes": dishes}
