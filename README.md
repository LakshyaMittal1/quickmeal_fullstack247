# 🍕 QuickMeal — Online Food Ordering & Delivery Platform

A full-stack, role-based food delivery web application built with **Python FastAPI** (backend) and **Vanilla HTML/CSS/JS** (frontend), using **MySQL** with raw SQL queries — no ORM.

---

## 👥 Team

| Name | Role in Project |
|------|----------------|
| **Lakshya Mittal** | Backend — Architecture, Database Design, Auth, Admin API |
| **Avi Khandelwal** | Backend — Business Logic, All Role Routers, Order System |
| **Prince Jain** | Frontend — Delivery Dashboard, Integration Testing |
| **Ishita Soni** | Frontend — Customer Dashboard, Integration Testing |

---

## 📌 Table of Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Roles & Permissions](#roles--permissions)
- [Database Schema](#database-schema)
- [API Reference](#api-reference)
- [Authentication](#authentication)
- [Getting Started](#getting-started)
- [Running the App](#running-the-app)
- [Frontend Pages](#frontend-pages)
- [Key Design Decisions](#key-design-decisions)
- [Full User Flow](#full-user-flow)

---

## Overview

QuickMeal is a multi-role food delivery platform where five types of users interact with each other:

- A **customer** browses restaurants, adds dishes to cart, places orders, and raises complaints
- A **restaurant owner** manages their menu, fees, and offer codes
- A **delivery partner** accepts and progresses order deliveries
- An **admin** manages the platform — registers restaurants, sets platform fees and offers
- A **care agent** views and resolves customer complaints

All data is persisted in a MySQL database. The backend exposes a REST API consumed by the frontend. Every operation — login, register, browse, order, deliver, complain, resolve — goes directly through the database with no caching or sessions.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend Framework | Python 3.10+ / FastAPI |
| Database | MySQL 8.0+ |
| DB Connectivity | `mysql-connector-python` (raw SQL, no ORM) |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| File Uploads | `python-multipart` (dish photos) |
| API Docs | Swagger UI (auto-generated at `/docs`) |
| Server | Uvicorn (ASGI) |

---

## Project Structure

```
quickmeal/
│
├── backend/
│   ├── main.py          # App entry point, router registration, CORS, startup
│   ├── database.py      # DB config, connection, helper functions, schema bootstrap
│   ├── deps.py          # Auth dependency — reads X-User-Id header, role guard
│   ├── auth.py          # Register & Login routes
│   ├── admin.py         # Admin routes — restaurants, platform fees & offers
│   ├── restaurant.py    # Restaurant routes — dishes, ordering toggle, fees & offers
│   ├── customer.py      # Customer routes — browse, cart, orders, complaints
│   ├── delivery.py      # Delivery routes — availability, order status progression
│   ├── care.py          # Care routes — view & resolve complaints
│   └── requirements.txt
│
└── frontend/
    ├── index.html           # Login & Register page
    ├── css/
    │   └── style.css        # Global styles
    ├── js/
    │   └── api.js           # Base fetch wrapper, session helpers, utilities
    └── pages/
        ├── admin.html       # Admin dashboard
        ├── restaurant.html  # Restaurant dashboard
        ├── customer.html    # Customer dashboard
        ├── delivery.html    # Delivery partner dashboard
        └── care.html        # Customer care dashboard
```

---

## Roles & Permissions

| Role | What They Can Do |
|------|-----------------|
| `admin` | Add restaurants, manage platform-wide fees and offer codes |
| `restaurant` | Manage own dishes (add/edit/delete/photo), toggle ordering on/off, add restaurant-level fees and offers |
| `customer` | Browse restaurants and menus, manage cart, place orders with offer codes, track orders, raise complaints |
| `delivery` | Toggle availability online/offline, view assigned orders, progress order status step by step |
| `care` | View all complaints, mark as in-progress, resolve with resolution notes |

---

## Database Schema

The database (`food_delivery`) is created automatically on first startup. It contains 10 tables:

```
users               — All platform users (all 5 roles in one table)
restaurants         — Restaurant records, linked to a restaurant-role user
dishes              — Menu items belonging to a restaurant
cart_items          — Active cart contents per customer
delivery_partners   — Delivery partner profile (availability, pin_code)
orders              — Placed orders with status, payment, totals
order_items         — Individual dishes within an order
fees                — Platform-level or restaurant-level fees
offers              — Discount offer codes (platform or restaurant)
complaints          — Customer complaints linked to orders
```

### Entity Relationships

```
users ──────────────────── restaurants (owner_id → users.id)
                                 │
                            dishes (restaurant_id)
                                 │
users (customer) ──── cart_items ──── dishes
         │
       orders ──── restaurants
         │    └─── delivery_partners ──── users (delivery)
         │    └─── offers
         │
    order_items ──── dishes
         │
    complaints ──── users (customer)
```

### Key Schema Choices

- **Single `users` table** with a `role` ENUM — simpler than separate tables per role
- **`delivery_partners`** is a separate table (not in users) because it needs extra fields like `pin_code` and `available` — auto-created on signup for delivery role
- **`fees` table** handles both platform and restaurant fees in one table using a `fee_type` ENUM and nullable `restaurant_id`
- **`offers` table** similarly handles both platform and restaurant offers
- **`autocommit: False`** — every request runs in a transaction, rolled back on any error

---

## API Reference

### Auth — `/api/auth`
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Create a new account |
| POST | `/api/auth/login` | Login, returns user info including `user_id` |

### Admin — `/api/admin` *(requires admin role)*
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/admin/restaurants` | Add a new restaurant |
| GET | `/api/admin/restaurants` | List all restaurants |
| POST | `/api/admin/fees` | Create a platform fee |
| GET | `/api/admin/fees` | List platform fees |
| PUT | `/api/admin/fees/{id}` | Update a platform fee |
| DELETE | `/api/admin/fees/{id}` | Delete a platform fee |
| POST | `/api/admin/offers` | Create a platform offer code |
| GET | `/api/admin/offers` | List platform offers |
| PUT | `/api/admin/offers/{id}` | Update a platform offer |
| DELETE | `/api/admin/offers/{id}` | Delete a platform offer |

### Restaurant — `/api/restaurant` *(requires restaurant role)*
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/restaurant/info` | Get own restaurant details |
| PUT | `/api/restaurant/ordering` | Toggle ordering on/off |
| GET | `/api/restaurant/dishes` | List own dishes |
| POST | `/api/restaurant/dishes` | Add a dish (multipart, supports photo) |
| PUT | `/api/restaurant/dishes/{id}` | Update a dish |
| DELETE | `/api/restaurant/dishes/{id}` | Delete a dish |
| GET | `/api/restaurant/fees` | List own restaurant fees |
| POST | `/api/restaurant/fees` | Add a restaurant fee |
| GET | `/api/restaurant/offers` | List own restaurant offers |
| POST | `/api/restaurant/offers` | Create a restaurant offer |
| PUT | `/api/restaurant/offers/{id}` | Update a restaurant offer |

### Customer — `/api/customer` *(requires customer role)*
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/customer/restaurants` | List open restaurants |
| GET | `/api/customer/restaurants/{id}/dishes` | View a restaurant's menu |
| GET | `/api/customer/cart` | View cart with totals |
| POST | `/api/customer/cart` | Add item to cart |
| DELETE | `/api/customer/cart/{item_id}` | Remove item from cart |
| DELETE | `/api/customer/cart` | Clear entire cart |
| POST | `/api/customer/orders` | Place order (applies fees + offer) |
| GET | `/api/customer/orders` | Order history |
| GET | `/api/customer/orders/{id}` | Track a specific order |
| POST | `/api/customer/complaints` | Raise a complaint |
| GET | `/api/customer/complaints` | View own complaints |

### Delivery — `/api/delivery` *(requires delivery role)*
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/delivery/status` | Get current availability status |
| PUT | `/api/delivery/availability` | Toggle online/offline |
| GET | `/api/delivery/orders` | View assigned orders |
| PUT | `/api/delivery/orders/{id}/status` | Advance order to next status |

### Care — `/api/care` *(requires care role)*
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/care/complaints` | View all complaints |
| PUT | `/api/care/complaints/{id}` | Update complaint status + add resolution notes |

---

## Authentication

This project uses a **simple, stateless header-based auth** — intentionally avoiding JWT tokens, bcrypt, or sessions.

### How it works

1. **Register** → user is inserted into the `users` table with plain-text password
2. **Login** → email + password are checked against the DB, `user_id` is returned
3. **Frontend** → stores `user_id` in `localStorage` after login
4. **Every protected request** → sends `X-User-Id: <id>` as an HTTP header
5. **Backend `deps.py`** → reads the header, looks up the user in DB, checks their role

```python
# deps.py — the entire auth system in ~20 lines
def get_current_user(x_user_id: int = Header(...), db=Depends(get_db)):
    _, cursor = db
    user = fetchone(cursor, "SELECT * FROM users WHERE id = %s", (x_user_id,))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def require_role(*roles):
    def checker(current_user=Depends(get_current_user)):
        if current_user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Access denied")
        return current_user
    return checker
```

### Why this approach?
For a college project and internal demo, this keeps the system transparent and easy to debug — every request is self-contained and readable. No token expiry, no refresh flows, no bcrypt overhead.

---

## Getting Started

### Prerequisites

- Python 3.10+
- MySQL 8.0+ running locally
- A browser (Chrome / Firefox)

### MySQL Setup

Make sure MySQL is running and accessible with:
```
host: localhost
user: root
password: 1234
```

> You can change these in `backend/database.py` under `DB_CONFIG`.

The database `food_delivery` and all tables are **created automatically** when the backend starts for the first time.

### Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**requirements.txt:**
```
fastapi==0.110.0
uvicorn[standard]==0.29.0
mysql-connector-python==8.3.0
python-multipart==0.0.9
aiofiles==23.2.1
```

---

## Running the App

### 1. Start the Backend

```bash
cd backend
uvicorn main:app --reload
```

The API will be live at `http://localhost:8000`
Swagger docs available at `http://localhost:8000/docs`

### 2. Open the Frontend

Open `frontend/index.html` directly in your browser, or use VS Code Live Server extension.

> **Important:** The frontend assumes the backend is at `http://localhost:8000`. If you change the port, update `BASE_URL` in `frontend/js/api.js`.

---

## Frontend Pages

| Page | File | Accessible By |
|------|------|--------------|
| Login / Register | `index.html` | Everyone |
| Admin Dashboard | `pages/admin.html` | admin |
| Restaurant Dashboard | `pages/restaurant.html` | restaurant |
| Customer Dashboard | `pages/customer.html` | customer |
| Delivery Dashboard | `pages/delivery.html` | delivery |
| Care Dashboard | `pages/care.html` | care |

After login, users are automatically redirected to their role's dashboard. Attempting to access another role's page will show "Access denied" and redirect to login.

### `js/api.js` — Shared Utilities

All pages share a common `api.js` file that provides:
- `apiFetch(method, path, body, user)` — base fetch wrapper with `X-User-Id` header injection and error handling
- `apiFormFetch(...)` — multipart form variant for dish photo uploads
- `saveSession / getSession / clearSession` — localStorage session management
- `requireLogin(roles)` — redirect guard for each page
- `redirectByRole(role)` — sends user to the right dashboard after login
- `showToast / showSpinner / hideSpinner` — UI helpers
- `formatCurrency / formatStatus / statusBadgeClass` — display formatters

---

## Key Design Decisions

### 1. Raw SQL over ORM
Every database query is written in plain SQL using `mysql-connector-python`. No SQLAlchemy, no Tortoise ORM. This keeps every query explicit and readable — you always know exactly what's hitting the database.

```python
# Example — how every query looks in the codebase
user = fetchone(cursor, "SELECT * FROM users WHERE email = %s", (email,))
```

### 2. Single `users` Table for All Roles
Rather than separate tables for customers, admins, etc., all users live in one `users` table with a `role` ENUM column. Role-specific behaviour is enforced in `deps.py` via `require_role()`.

### 3. Automatic DB Bootstrap
`database.py` contains the full schema SQL. On startup, `init_db()` creates the database and all tables if they don't exist. No migrations, no setup scripts — just run the server.

### 4. Transaction Safety
The `get_db()` dependency yields a `(conn, cursor)` pair. It commits on success and rolls back on any exception. This means operations like "place order → insert order items → clear cart" are atomic — if any step fails, nothing is saved.

```python
def get_db():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        yield conn, cursor
        conn.commit()       # success → commit
    except Exception:
        conn.rollback()     # failure → rollback everything
        raise
    finally:
        cursor.close()
        conn.close()
```

### 5. Order Placement Logic
The most complex operation in the system. In a single transaction it:
1. Validates the cart is not empty
2. Ensures all items are from one restaurant
3. Checks the restaurant is accepting orders
4. Calculates subtotal
5. Applies platform fees (fixed or percentage)
6. Applies restaurant fees (fixed or percentage)
7. Validates and applies offer code discount
8. Finds nearest available delivery partner by PIN code
9. Inserts the order record
10. Inserts all order items
11. Clears the customer's cart

### 6. Delivery Partner Auto-Creation
When a user registers with `role = "delivery"`, a corresponding row is automatically inserted into the `delivery_partners` table. This ensures the delivery profile always exists when the partner logs in.

### 7. Order Status State Machine
Order status follows a strict one-way progression enforced in the backend:

```
placed → confirmed → preparing → out_for_delivery → delivered
```

The delivery partner can only move to the next status — skipping or going backwards is rejected with a `400` error.

---

## Full User Flow

```
[Admin]      Register → Add Restaurant → Add Platform Fee → Add Platform Offer
                │
                ▼
[Restaurant] Register → (Admin assigns restaurant) → Add Dishes → Add Fee → Add Offer
                │
                ▼
[Delivery]   Register → Go Online
                │
                ▼
[Customer]   Register → Browse → Add to Cart → Place Order (with offer code)
                │
                ▼
[Delivery]   Confirm → Preparing → Out for Delivery → Delivered
                │
                ▼
[Customer]   Track Order → Raise Complaint
                │
                ▼
[Care]       View Complaint → Mark In Progress → Resolve with Notes
                │
                ▼
[Customer]   View resolved complaint with resolution notes ✅
```

---

## Notes

- Dish photos are stored in `backend/static/images/` and served at `/static/images/<filename>`
- The `static/` directory is created automatically on startup
- All monetary values are stored as `DECIMAL(10,2)` in the database
- Offer codes are case-insensitive on the frontend (converted to uppercase before sending)
- A delivery partner must be **online** (`available = 1`) before a customer places an order, otherwise no partner gets assigned
