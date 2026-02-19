import mysql.connector

DB_CONFIG = {
    "host":       "localhost",
    "user":       "root",
    "password":   "1234",
    "database":   "food_delivery",
    "autocommit": False,
}


def get_db():
    """FastAPI dependency — yields (conn, cursor). Auto-commits or rolls back."""
    conn   = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    try:
        yield conn, cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetchone(cursor, query, params=()):
    cursor.execute(query, params)
    return cursor.fetchone()


def fetchall(cursor, query, params=()):
    cursor.execute(query, params)
    return cursor.fetchall()


def execute(cursor, query, params=()):
    cursor.execute(query, params)
    return cursor.lastrowid


# ── Schema ────────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100)  NOT NULL,
    email      VARCHAR(150)  NOT NULL UNIQUE,
    password   VARCHAR(255)  NOT NULL,
    role       ENUM('admin','restaurant','customer','delivery','care') NOT NULL,
    phone      VARCHAR(20),
    address    VARCHAR(255),
    pin_code   VARCHAR(10),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS restaurants (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(150) NOT NULL,
    pin_code         VARCHAR(10)  NOT NULL,
    status           TINYINT(1)   DEFAULT 1,
    ordering_enabled TINYINT(1)   DEFAULT 1,
    owner_id         INT          NOT NULL,
    created_at       DATETIME     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS dishes (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(150)  NOT NULL,
    price         DECIMAL(10,2) NOT NULL,
    photo_path    VARCHAR(255),
    available     TINYINT(1)    DEFAULT 1,
    restaurant_id INT           NOT NULL,
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cart_items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    dish_id     INT NOT NULL,
    quantity    INT NOT NULL DEFAULT 1,
    FOREIGN KEY (customer_id) REFERENCES users(id),
    FOREIGN KEY (dish_id)     REFERENCES dishes(id)
);

CREATE TABLE IF NOT EXISTS delivery_partners (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT         NOT NULL UNIQUE,
    pin_code  VARCHAR(10) NOT NULL,
    available TINYINT(1)  DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS offers (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    offer_type       ENUM('platform','restaurant') NOT NULL,
    code             VARCHAR(50)   NOT NULL UNIQUE,
    discount_percent DECIMAL(5,2)  NOT NULL,
    min_order_value  DECIMAL(10,2) DEFAULT 0.00,
    max_discount     DECIMAL(10,2),
    active           TINYINT(1)    DEFAULT 1,
    restaurant_id    INT,
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
);

CREATE TABLE IF NOT EXISTS fees (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    fee_type      ENUM('platform','restaurant') NOT NULL,
    name          VARCHAR(100)  NOT NULL,
    amount        DECIMAL(10,2) NOT NULL,
    is_percentage TINYINT(1)    DEFAULT 0,
    restaurant_id INT,
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
);

CREATE TABLE IF NOT EXISTS orders (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    customer_id         INT           NOT NULL,
    restaurant_id       INT           NOT NULL,
    delivery_partner_id INT,
    status              ENUM('placed','confirmed','preparing','out_for_delivery','delivered','cancelled') DEFAULT 'placed',
    payment_mode        ENUM('cash','card','upi') NOT NULL,
    total_price         DECIMAL(10,2) NOT NULL,
    discount            DECIMAL(10,2) DEFAULT 0.00,
    delivery_fee        DECIMAL(10,2) DEFAULT 0.00,
    offer_id            INT,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id)         REFERENCES users(id),
    FOREIGN KEY (restaurant_id)       REFERENCES restaurants(id),
    FOREIGN KEY (delivery_partner_id) REFERENCES delivery_partners(id),
    FOREIGN KEY (offer_id)            REFERENCES offers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    order_id   INT           NOT NULL,
    dish_id    INT           NOT NULL,
    quantity   INT           NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (dish_id)  REFERENCES dishes(id)
);

CREATE TABLE IF NOT EXISTS complaints (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    customer_id      INT  NOT NULL,
    order_id         INT  NOT NULL,
    description      TEXT NOT NULL,
    status           ENUM('open','in_progress','resolved') DEFAULT 'open',
    resolution_notes TEXT,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES users(id),
    FOREIGN KEY (order_id)    REFERENCES orders(id)
);
"""


def init_db():
    conn = mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
    )
    cur = conn.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS food_delivery CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cur.execute("USE food_delivery")
    for stmt in SCHEMA_SQL.strip().split(";"):
        s = stmt.strip()
        if s:
            cur.execute(s)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Database ready.")
