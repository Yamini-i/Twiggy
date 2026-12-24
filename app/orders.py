from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from app import service
from app.auth import current_user

router = APIRouter(prefix="/api")

class CartItem(BaseModel):
    dish_id: str
    quantity: int = Field(1, ge=-50, le=50)

class Place(BaseModel):
    confirmation_id: str
    confirm_extra: bool = False

@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user=Depends(current_user)):
    return service.menu(user, restaurant_id)

@router.post("/cart")
def add(item: CartItem, user=Depends(current_user)):
    return service.add_to_cart(user, item.dish_id, item.quantity)

@router.get("/cart")
def view(user=Depends(current_user)):
    return service.view_cart(user)

@router.post("/orders/preview")
def preview(user=Depends(current_user)):
    return service.preview_order(user)

@router.post("/orders")
def place(body: Place, user=Depends(current_user)):
    return service.place_order(user, body.confirmation_id, body.confirm_extra)

@router.get("/orders/{order_id}")
def track(order_id: str, user=Depends(current_user)):
    return service.track_order(user, order_id)

@router.post("/orders/{order_id}/cancel")
def cancel(order_id: str, user=Depends(current_user)):
    return service.cancel_order(user, order_id)
