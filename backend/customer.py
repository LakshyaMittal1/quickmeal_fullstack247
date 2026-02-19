from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from database import get_db, fetchone, fetchall, execute
from deps import require_role

router        = APIRouter(prefix="/api/customer", tags=["Customer"])
customer_only = require_role("customer")


# ── Schemas ───────────────────────────────────────────────────────────────────

class CartAdd(BaseModel):
    dish_id:  int
    quantity: Optional[int] = 1

class OrderPlace(BaseModel):
    payment_mode: str            # cash | card | upi
    offer_code:   Optional[str] = None

class ComplaintCreate(BaseModel):
    order_id:    int
    description: str


# ── Browse ────────────────────────────────────────────────────────────────────

@router.get("/restaurants")
def browse_restaurants(db=Depends(get_db), _=Depends(customer_only)):
    _, cursor = db
    return fetchall(cursor,
        "SELECT * FROM restaurants WHERE status = 1 AND ordering_enabled = 1 ORDER BY name")


@router.get("/restaurants/{restaurant_id}/dishes")
def view_menu(restaurant_id: int, db=Depends(get_db), _=Depends(customer_only)):
    _, cursor = db
    if not fetchone(cursor, "SELECT id FROM restaurants WHERE id = %s", (restaurant_id,)):
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return fetchall(cursor,
        "SELECT * FROM dishes WHERE restaurant_id = %s AND available = 1", (restaurant_id,))


# ── Cart ──────────────────────────────────────────────────────────────────────

@router.get("/cart")
def view_cart(db=Depends(get_db), me=Depends(customer_only)):
    _, cursor = db
    rows = fetchall(cursor, """
        SELECT ci.id, ci.quantity, d.id AS dish_id, d.name AS dish_name,
               d.price, (d.price * ci.quantity) AS subtotal
        FROM cart_items ci
        JOIN dishes d ON d.id = ci.dish_id
        WHERE ci.customer_id = %s
    """, (me["id"],))

    total = sum(float(r["subtotal"]) for r in rows)
    return {"items": rows, "total": round(total, 2)}


@router.post("/cart", status_code=201)
def add_to_cart(payload: CartAdd, db=Depends(get_db), me=Depends(customer_only)):
    conn, cursor = db

    dish = fetchone(cursor, "SELECT * FROM dishes WHERE id = %s AND available = 1", (payload.dish_id,))
    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found or unavailable")

    existing = fetchone(cursor,
        "SELECT * FROM cart_items WHERE customer_id = %s AND dish_id = %s",
        (me["id"], payload.dish_id))

    if existing:
        execute(cursor,
            "UPDATE cart_items SET quantity = quantity + %s WHERE id = %s",
            (payload.quantity, existing["id"]))
    else:
        execute(cursor,
            "INSERT INTO cart_items (customer_id, dish_id, quantity) VALUES (%s, %s, %s)",
            (me["id"], payload.dish_id, payload.quantity))

    return {"message": "Item added to cart"}


@router.delete("/cart/{item_id}", status_code=204)
def remove_cart_item(item_id: int, db=Depends(get_db), me=Depends(customer_only)):
    conn, cursor = db
    if not fetchone(cursor, "SELECT id FROM cart_items WHERE id = %s AND customer_id = %s", (item_id, me["id"])):
        raise HTTPException(status_code=404, detail="Cart item not found")
    execute(cursor, "DELETE FROM cart_items WHERE id = %s", (item_id,))


@router.delete("/cart", status_code=204)
def clear_cart(db=Depends(get_db), me=Depends(customer_only)):
    conn, cursor = db
    execute(cursor, "DELETE FROM cart_items WHERE customer_id = %s", (me["id"],))


# ── Orders ────────────────────────────────────────────────────────────────────

def _build_order(cursor, order):
    items = fetchall(cursor, """
        SELECT oi.dish_id, d.name AS dish_name, oi.quantity, oi.unit_price
        FROM order_items oi
        JOIN dishes d ON d.id = oi.dish_id
        WHERE oi.order_id = %s
    """, (order["id"],))
    restaurant = fetchone(cursor, "SELECT name FROM restaurants WHERE id = %s", (order["restaurant_id"],))
    return {**order, "restaurant_name": restaurant["name"] if restaurant else "Unknown", "items": items}


@router.post("/orders", status_code=201)
def place_order(payload: OrderPlace, db=Depends(get_db), me=Depends(customer_only)):
    conn, cursor = db

    # Load cart
    cart = fetchall(cursor, """
        SELECT ci.quantity, d.id AS dish_id, d.price, d.restaurant_id, d.available
        FROM cart_items ci
        JOIN dishes d ON d.id = ci.dish_id
        WHERE ci.customer_id = %s
    """, (me["id"],))

    if not cart:
        raise HTTPException(status_code=400, detail="Cart is empty")

    restaurant_ids = set(r["restaurant_id"] for r in cart)
    if len(restaurant_ids) > 1:
        raise HTTPException(status_code=400, detail="Cart has items from multiple restaurants")

    restaurant_id = list(restaurant_ids)[0]
    restaurant    = fetchone(cursor, "SELECT * FROM restaurants WHERE id = %s", (restaurant_id,))
    if not restaurant["ordering_enabled"]:
        raise HTTPException(status_code=400, detail="Restaurant is not accepting orders right now")

    subtotal = sum(float(r["price"]) * r["quantity"] for r in cart)

    # Fees
    fees = (fetchall(cursor, "SELECT * FROM fees WHERE fee_type = 'platform'") +
            fetchall(cursor, "SELECT * FROM fees WHERE fee_type = 'restaurant' AND restaurant_id = %s", (restaurant_id,)))
    delivery_fee = sum(
        subtotal * (float(f["amount"]) / 100) if f["is_percentage"] else float(f["amount"])
        for f in fees
    )

    # Offer
    discount = 0.0
    offer_id = None
    if payload.offer_code:
        offer = fetchone(cursor, "SELECT * FROM offers WHERE code = %s AND active = 1", (payload.offer_code,))
        if not offer:
            raise HTTPException(status_code=400, detail="Invalid or inactive offer code")
        if offer["offer_type"] == "restaurant" and offer["restaurant_id"] != restaurant_id:
            raise HTTPException(status_code=400, detail="Offer not valid for this restaurant")
        if subtotal < float(offer["min_order_value"]):
            raise HTTPException(status_code=400, detail=f"Minimum order value is ₹{offer['min_order_value']}")
        discount = subtotal * float(offer["discount_percent"]) / 100
        if offer.get("max_discount"):
            discount = min(discount, float(offer["max_discount"]))
        discount = round(discount, 2)
        offer_id = offer["id"]

    total = round(subtotal - discount + delivery_fee, 2)

    # Find delivery partner
    partner = (
        fetchone(cursor, "SELECT * FROM delivery_partners WHERE available = 1 AND pin_code = %s LIMIT 1",
                 (restaurant["pin_code"],)) or
        fetchone(cursor, "SELECT * FROM delivery_partners WHERE available = 1 LIMIT 1")
    )

    order_id = execute(cursor, """
        INSERT INTO orders
            (customer_id, restaurant_id, delivery_partner_id, payment_mode,
             total_price, discount, delivery_fee, offer_id, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'placed')
    """, (me["id"], restaurant_id,
          partner["id"] if partner else None,
          payload.payment_mode, total,
          discount, round(delivery_fee, 2), offer_id))

    for r in cart:
        execute(cursor,
            "INSERT INTO order_items (order_id, dish_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
            (order_id, r["dish_id"], r["quantity"], float(r["price"])))

    execute(cursor, "DELETE FROM cart_items WHERE customer_id = %s", (me["id"],))

    order = fetchone(cursor, "SELECT * FROM orders WHERE id = %s", (order_id,))
    return _build_order(cursor, order)


@router.get("/orders")
def order_history(db=Depends(get_db), me=Depends(customer_only)):
    _, cursor = db
    orders = fetchall(cursor,
        "SELECT * FROM orders WHERE customer_id = %s ORDER BY created_at DESC", (me["id"],))
    return [_build_order(cursor, o) for o in orders]


@router.get("/orders/{order_id}")
def track_order(order_id: int, db=Depends(get_db), me=Depends(customer_only)):
    _, cursor = db
    order = fetchone(cursor,
        "SELECT * FROM orders WHERE id = %s AND customer_id = %s", (order_id, me["id"]))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return _build_order(cursor, order)


# ── Complaints ────────────────────────────────────────────────────────────────

@router.post("/complaints", status_code=201)
def raise_complaint(payload: ComplaintCreate, db=Depends(get_db), me=Depends(customer_only)):
    conn, cursor = db
    if not fetchone(cursor, "SELECT id FROM orders WHERE id = %s AND customer_id = %s",
                    (payload.order_id, me["id"])):
        raise HTTPException(status_code=404, detail="Order not found")
    new_id = execute(cursor,
        "INSERT INTO complaints (customer_id, order_id, description) VALUES (%s, %s, %s)",
        (me["id"], payload.order_id, payload.description))
    return fetchone(cursor, "SELECT * FROM complaints WHERE id = %s", (new_id,))


@router.get("/complaints")
def my_complaints(db=Depends(get_db), me=Depends(customer_only)):
    _, cursor = db
    return fetchall(cursor,
        "SELECT * FROM complaints WHERE customer_id = %s ORDER BY created_at DESC", (me["id"],))
