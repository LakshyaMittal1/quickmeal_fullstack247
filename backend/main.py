from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from database import init_db
import auth, admin, restaurant, customer, delivery, care

app = FastAPI(
    title="🍕 QuickMeal API",
    description="""
No sessions, no tokens. Just plain DB operations.

**Login / Register** → get back `user_id` → store it on the frontend.

**All protected routes** → send `X-User-Id: <user_id>` header.
    """,
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("static/images", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(restaurant.router)
app.include_router(customer.router)
app.include_router(delivery.router)
app.include_router(care.router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", tags=["Health"])
def root():
    return {"status": "🍕 QuickMeal API running", "docs": "/docs"}
