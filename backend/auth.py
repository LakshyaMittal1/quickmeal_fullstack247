from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from database import get_db, fetchone, execute

router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ── Request schemas ───────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name:     str
    email:    str
    password: str
    role:     str            # admin | restaurant | customer | delivery | care
    phone:    Optional[str] = None
    address:  Optional[str] = None
    pin_code: Optional[str] = None


class LoginRequest(BaseModel):
    email:    str
    password: str


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/register", status_code=201)
def register(payload: RegisterRequest, db=Depends(get_db)):
    conn, cursor = db

    # Validate role
    allowed_roles = {"admin", "restaurant", "customer", "delivery", "care"}
    if payload.role not in allowed_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed: {allowed_roles}")

    # Check duplicate email
    if fetchone(cursor, "SELECT id FROM users WHERE email = %s", (payload.email,)):
        raise HTTPException(status_code=400, detail="Email already registered")

    # Insert user
    user_id = execute(
        cursor,
        "INSERT INTO users (name, email, password, role, phone, address, pin_code) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (payload.name, payload.email, payload.password, payload.role,
         payload.phone, payload.address, payload.pin_code)
    )

    # Delivery role → auto-create delivery_partners row
    if payload.role == "delivery":
        execute(
            cursor,
            "INSERT INTO delivery_partners (user_id, pin_code) VALUES (%s, %s)",
            (user_id, payload.pin_code or "000000")
        )

    return {
        "message":  "Registered successfully",
        "user_id":  user_id,
        "name":     payload.name,
        "email":    payload.email,
        "role":     payload.role,
    }


@router.post("/login")
def login(payload: LoginRequest, db=Depends(get_db)):
    _, cursor = db

    user = fetchone(cursor, "SELECT * FROM users WHERE email = %s", (payload.email,))

    if not user:
        raise HTTPException(status_code=401, detail="No account found with that email")

    if user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Incorrect password")

    # Return everything the frontend needs to store
    return {
        "message":  "Login successful",
        "user_id":  user["id"],
        "name":     user["name"],
        "email":    user["email"],
        "role":     user["role"],
        "phone":    user.get("phone"),
        "address":  user.get("address"),
        "pin_code": user.get("pin_code"),
    }
