from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db, fetchone, fetchall, execute
from deps import require_role

router        = APIRouter(prefix="/api/delivery", tags=["Delivery"])
delivery_only = require_role("delivery")

STATUS_TRANSITIONS = {
    "placed":           "confirmed",
    "confirmed":        "preparing",
    "preparing":        "out_for_delivery",
    "out_for_delivery": "delivered",
}


class StatusUpdate(BaseModel):
    status: str

class AvailabilityToggle(BaseModel):
    available: bool


def get_partner(cursor, user_id):
    p = fetchone(cursor, "SELECT * FROM delivery_partners WHERE user_id = %s", (user_id,))
    if not p:
        raise HTTPException(status_code=404, detail="Delivery profile not found")
    return p


def build_order(cursor, order):
    items = fetchall(cursor, """
        SELECT oi.dish_id, d.name AS dish_name, oi.quantity, oi.unit_price
        FROM order_items oi JOIN dishes d ON d.id = oi.dish_id
        WHERE oi.order_id = %s
    """, (order["id"],))
    restaurant = fetchone(cursor, "SELECT name FROM restaurants WHERE id = %s", (order["restaurant_id"],))
    return {**order, "restaurant_name": restaurant["name"] if restaurant else "Unknown", "items": items}


@router.get("/status")
def get_status(db=Depends(get_db), me=Depends(delivery_only)):
    """Returns current availability of the delivery partner."""
    _, cursor = db
    p = get_partner(cursor, me["id"])
    return {"available": bool(p["available"])}


@router.put("/availability")
def toggle_availability(payload: AvailabilityToggle, db=Depends(get_db), me=Depends(delivery_only)):
    conn, cursor = db
    p = get_partner(cursor, me["id"])
    execute(cursor, "UPDATE delivery_partners SET available = %s WHERE id = %s",
            (int(payload.available), p["id"]))
    return {"available": payload.available}


@router.get("/orders")
def my_orders(db=Depends(get_db), me=Depends(delivery_only)):
    _, cursor = db
    p      = get_partner(cursor, me["id"])
    orders = fetchall(cursor,
        "SELECT * FROM orders WHERE delivery_partner_id = %s ORDER BY created_at DESC", (p["id"],))
    return [build_order(cursor, o) for o in orders]


@router.put("/orders/{order_id}/status")
def update_status(order_id: int, payload: StatusUpdate, db=Depends(get_db), me=Depends(delivery_only)):
    conn, cursor = db
    p     = get_partner(cursor, me["id"])
    order = fetchone(cursor,
        "SELECT * FROM orders WHERE id = %s AND delivery_partner_id = %s", (order_id, p["id"]))
    if not order:
        raise HTTPException(status_code=404, detail="Order not assigned to you")

    allowed = STATUS_TRANSITIONS.get(order["status"])
    if payload.status != allowed:
        raise HTTPException(status_code=400,
            detail=f"Cannot go from '{order['status']}' to '{payload.status}'. Next allowed: '{allowed}'")

    execute(cursor, "UPDATE orders SET status = %s WHERE id = %s", (payload.status, order_id))
    return {"order_id": order_id, "new_status": payload.status}
