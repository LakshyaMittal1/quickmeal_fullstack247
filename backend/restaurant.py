from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import Optional, List
from pydantic import BaseModel
import os, shutil, uuid
from database import get_db, fetchone, fetchall, execute
from deps import require_role

router          = APIRouter(prefix="/api/restaurant", tags=["Restaurant"])
restaurant_only = require_role("restaurant")

UPLOAD_DIR = "static/images"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── Schemas ───────────────────────────────────────────────────────────────────

class DishUpdate(BaseModel):
    name:      Optional[str]   = None
    price:     Optional[float] = None
    available: Optional[bool]  = None

class OrderingToggle(BaseModel):
    ordering_enabled: bool

class FeeCreate(BaseModel):
    name:          str
    amount:        float
    is_percentage: Optional[bool] = False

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


# ── Helper ────────────────────────────────────────────────────────────────────

def get_my_restaurant(cursor, user_id):
    r = fetchone(cursor, "SELECT * FROM restaurants WHERE owner_id = %s", (user_id,))
    if not r:
        raise HTTPException(status_code=404, detail="No restaurant found for this account")
    return r


# ── Restaurant info ───────────────────────────────────────────────────────────

@router.get("/info")
def my_restaurant(db=Depends(get_db), me=Depends(restaurant_only)):
    _, cursor = db
    return get_my_restaurant(cursor, me["id"])


@router.put("/ordering")
def toggle_ordering(payload: OrderingToggle, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    execute(cursor, "UPDATE restaurants SET ordering_enabled = %s WHERE id = %s",
            (int(payload.ordering_enabled), r["id"]))
    return fetchone(cursor, "SELECT * FROM restaurants WHERE id = %s", (r["id"],))


# ── Dishes ────────────────────────────────────────────────────────────────────

@router.get("/dishes")
def list_dishes(db=Depends(get_db), me=Depends(restaurant_only)):
    _, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    return fetchall(cursor, "SELECT * FROM dishes WHERE restaurant_id = %s", (r["id"],))


@router.post("/dishes", status_code=201)
def add_dish(
    name:      str                  = Form(...),
    price:     float                = Form(...),
    available: bool                 = Form(True),
    photo:     Optional[UploadFile] = File(None),
    db=Depends(get_db),
    me=Depends(restaurant_only),
):
    conn, cursor = db
    r = get_my_restaurant(cursor, me["id"])

    photo_path = None
    if photo and photo.filename:
        ext      = photo.filename.rsplit(".", 1)[-1].lower()
        filename = f"{uuid.uuid4()}.{ext}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        with open(filepath, "wb") as f:
            shutil.copyfileobj(photo.file, f)
        photo_path = filepath

    new_id = execute(
        cursor,
        "INSERT INTO dishes (name, price, available, photo_path, restaurant_id) VALUES (%s, %s, %s, %s, %s)",
        (name, price, int(available), photo_path, r["id"])
    )
    return fetchone(cursor, "SELECT * FROM dishes WHERE id = %s", (new_id,))


@router.put("/dishes/{dish_id}")
def update_dish(dish_id: int, payload: DishUpdate, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r    = get_my_restaurant(cursor, me["id"])
    dish = fetchone(cursor, "SELECT * FROM dishes WHERE id = %s AND restaurant_id = %s", (dish_id, r["id"]))
    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")

    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if updates:
        set_clause = ", ".join(f"{k} = %s" for k in updates)
        execute(cursor, f"UPDATE dishes SET {set_clause} WHERE id = %s", (*updates.values(), dish_id))

    return fetchone(cursor, "SELECT * FROM dishes WHERE id = %s", (dish_id,))


@router.delete("/dishes/{dish_id}", status_code=204)
def delete_dish(dish_id: int, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    if not fetchone(cursor, "SELECT id FROM dishes WHERE id = %s AND restaurant_id = %s", (dish_id, r["id"])):
        raise HTTPException(status_code=404, detail="Dish not found")
    execute(cursor, "DELETE FROM dishes WHERE id = %s", (dish_id,))


# ── Fees ──────────────────────────────────────────────────────────────────────

@router.get("/fees")
def list_fees(db=Depends(get_db), me=Depends(restaurant_only)):
    _, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    return fetchall(cursor, "SELECT * FROM fees WHERE restaurant_id = %s", (r["id"],))


@router.post("/fees", status_code=201)
def create_fee(payload: FeeCreate, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    new_id = execute(
        cursor,
        "INSERT INTO fees (fee_type, name, amount, is_percentage, restaurant_id) VALUES ('restaurant', %s, %s, %s, %s)",
        (payload.name, payload.amount, int(payload.is_percentage), r["id"])
    )
    return fetchone(cursor, "SELECT * FROM fees WHERE id = %s", (new_id,))


# ── Offers ────────────────────────────────────────────────────────────────────

@router.get("/offers")
def list_offers(db=Depends(get_db), me=Depends(restaurant_only)):
    _, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    return fetchall(cursor, "SELECT * FROM offers WHERE restaurant_id = %s", (r["id"],))


@router.post("/offers", status_code=201)
def create_offer(payload: OfferCreate, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r = get_my_restaurant(cursor, me["id"])
    if fetchone(cursor, "SELECT id FROM offers WHERE code = %s", (payload.code,)):
        raise HTTPException(status_code=400, detail="Offer code already exists")

    new_id = execute(
        cursor,
        "INSERT INTO offers (offer_type, code, discount_percent, min_order_value, max_discount, restaurant_id) "
        "VALUES ('restaurant', %s, %s, %s, %s, %s)",
        (payload.code, payload.discount_percent, payload.min_order_value, payload.max_discount, r["id"])
    )
    return fetchone(cursor, "SELECT * FROM offers WHERE id = %s", (new_id,))


@router.put("/offers/{offer_id}")
def update_offer(offer_id: int, payload: OfferUpdate, db=Depends(get_db), me=Depends(restaurant_only)):
    conn, cursor = db
    r     = get_my_restaurant(cursor, me["id"])
    offer = fetchone(cursor, "SELECT * FROM offers WHERE id = %s AND restaurant_id = %s", (offer_id, r["id"]))
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if updates:
        set_clause = ", ".join(f"{k} = %s" for k in updates)
        execute(cursor, f"UPDATE offers SET {set_clause} WHERE id = %s", (*updates.values(), offer_id))

    return fetchone(cursor, "SELECT * FROM offers WHERE id = %s", (offer_id,))
