from fastapi import APIRouter, Depends, HTTPException
from typing import List
from pydantic import BaseModel
from typing import Optional
from database import get_db, fetchone, fetchall, execute
from deps import require_role

router     = APIRouter(prefix="/api/admin", tags=["Admin"])
admin_only = require_role("admin")


# ── Schemas ───────────────────────────────────────────────────────────────────

class RestaurantCreate(BaseModel):
    name:     str
    pin_code: str
    owner_id: int

class FeeCreate(BaseModel):
    name:          str
    amount:        float
    is_percentage: Optional[bool] = False

class FeeUpdate(BaseModel):
    name:          Optional[str]   = None
    amount:        Optional[float] = None
    is_percentage: Optional[bool]  = None

class OfferCreate(BaseModel):
    code:             str
    discount_percent: float
    min_order_value:  Optional[float] = 0.0
    max_discount:     Optional[float] = None

class OfferUpdate(BaseModel):
    discount_percent: Optional[float] = None
    min_order_value:  Optional[float] = None
    max_discount:     Optional[float] = None
    active:           Optional[bool]  = None


# ── Restaurants ───────────────────────────────────────────────────────────────

@router.post("/restaurants", status_code=201)
def add_restaurant(payload: RestaurantCreate, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db

    owner = fetchone(cursor, "SELECT id, role FROM users WHERE id = %s", (payload.owner_id,))
    if not owner:
        raise HTTPException(status_code=404, detail="Owner not found")
    if owner["role"] != "restaurant":
        raise HTTPException(status_code=400, detail="Owner must have 'restaurant' role")

    new_id = execute(
        cursor,
        "INSERT INTO restaurants (name, pin_code, owner_id) VALUES (%s, %s, %s)",
        (payload.name, payload.pin_code, payload.owner_id)
    )
    return fetchone(cursor, "SELECT * FROM restaurants WHERE id = %s", (new_id,))


@router.get("/restaurants")
def list_restaurants(db=Depends(get_db), _=Depends(admin_only)):
    _, cursor = db
    return fetchall(cursor, "SELECT * FROM restaurants ORDER BY id")


# ── Platform Fees ─────────────────────────────────────────────────────────────

@router.post("/fees", status_code=201)
def create_fee(payload: FeeCreate, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    new_id = execute(
        cursor,
        "INSERT INTO fees (fee_type, name, amount, is_percentage) VALUES ('platform', %s, %s, %s)",
        (payload.name, payload.amount, int(payload.is_percentage))
    )
    return fetchone(cursor, "SELECT * FROM fees WHERE id = %s", (new_id,))


@router.get("/fees")
def list_fees(db=Depends(get_db), _=Depends(admin_only)):
    _, cursor = db
    return fetchall(cursor, "SELECT * FROM fees WHERE fee_type = 'platform'")


@router.put("/fees/{fee_id}")
def update_fee(fee_id: int, payload: FeeUpdate, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    fee = fetchone(cursor, "SELECT * FROM fees WHERE id = %s AND fee_type = 'platform'", (fee_id,))
    if not fee:
        raise HTTPException(status_code=404, detail="Fee not found")

    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if updates:
        set_clause = ", ".join(f"{k} = %s" for k in updates)
        execute(cursor, f"UPDATE fees SET {set_clause} WHERE id = %s", (*updates.values(), fee_id))

    return fetchone(cursor, "SELECT * FROM fees WHERE id = %s", (fee_id,))


@router.delete("/fees/{fee_id}", status_code=204)
def delete_fee(fee_id: int, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    if not fetchone(cursor, "SELECT id FROM fees WHERE id = %s AND fee_type = 'platform'", (fee_id,)):
        raise HTTPException(status_code=404, detail="Fee not found")
    execute(cursor, "DELETE FROM fees WHERE id = %s", (fee_id,))


# ── Platform Offers ───────────────────────────────────────────────────────────

@router.post("/offers", status_code=201)
def create_offer(payload: OfferCreate, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    if fetchone(cursor, "SELECT id FROM offers WHERE code = %s", (payload.code,)):
        raise HTTPException(status_code=400, detail="Offer code already exists")

    new_id = execute(
        cursor,
        "INSERT INTO offers (offer_type, code, discount_percent, min_order_value, max_discount) "
        "VALUES ('platform', %s, %s, %s, %s)",
        (payload.code, payload.discount_percent, payload.min_order_value, payload.max_discount)
    )
    return fetchone(cursor, "SELECT * FROM offers WHERE id = %s", (new_id,))


@router.get("/offers")
def list_offers(db=Depends(get_db), _=Depends(admin_only)):
    _, cursor = db
    return fetchall(cursor, "SELECT * FROM offers WHERE offer_type = 'platform'")


@router.put("/offers/{offer_id}")
def update_offer(offer_id: int, payload: OfferUpdate, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    offer = fetchone(cursor, "SELECT * FROM offers WHERE id = %s AND offer_type = 'platform'", (offer_id,))
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if updates:
        set_clause = ", ".join(f"{k} = %s" for k in updates)
        execute(cursor, f"UPDATE offers SET {set_clause} WHERE id = %s", (*updates.values(), offer_id))

    return fetchone(cursor, "SELECT * FROM offers WHERE id = %s", (offer_id,))


@router.delete("/offers/{offer_id}", status_code=204)
def delete_offer(offer_id: int, db=Depends(get_db), _=Depends(admin_only)):
    conn, cursor = db
    if not fetchone(cursor, "SELECT id FROM offers WHERE id = %s AND offer_type = 'platform'", (offer_id,)):
        raise HTTPException(status_code=404, detail="Offer not found")
    execute(cursor, "DELETE FROM offers WHERE id = %s", (offer_id,))
